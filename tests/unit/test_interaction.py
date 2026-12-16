"""Unit tests for InteractionRecord (AR-013)."""

from __future__ import annotations

import pytest

from agentreplay import (
    InteractionKind,
    InteractionRecord,
    SpanKind,
    build_match_key,
)
from agentreplay.core.interaction import REDACTION_MARKER
from agentreplay.exceptions import AgentReplayError


def test_create_computes_stable_match_key() -> None:
    first = InteractionRecord.create(
        span_id="s1",
        name="search",
        kind=InteractionKind.TOOL,
        request={"q": "docs", "limit": 3},
        response={"hits": [1, 2]},
    )
    second = InteractionRecord.create(
        span_id="s2",
        name="search",
        kind="tool",
        request={"limit": 3, "q": "docs"},
    )
    assert first.match_key == second.match_key
    assert first.match_key.startswith("tool:search:")
    assert first.response == {"hits": [1, 2]}


def test_match_key_changes_with_request() -> None:
    a = build_match_key(kind="tool", name="x", request={"a": 1})
    b = build_match_key(kind="tool", name="x", request={"a": 2})
    assert a != b


def test_round_trip_serialization() -> None:
    record = InteractionRecord.create(
        span_id="span-1",
        name="chat",
        kind=SpanKind.LLM,
        request={"messages": [{"role": "user", "content": "hi"}]},
        response={"content": "hello"},
    )
    restored = InteractionRecord.from_dict(record.to_dict())
    assert restored.id == record.id
    assert restored.span_id == "span-1"
    assert restored.kind is InteractionKind.LLM
    assert restored.match_key == record.match_key
    assert restored.request == record.request
    assert restored.response == record.response
    assert restored.schema_version == record.schema_version


def test_redaction_markers() -> None:
    record = InteractionRecord.create(
        span_id="s1",
        name="http",
        kind=InteractionKind.HTTP,
        request={"Authorization": "Bearer secret"},
        response={"ok": True},
    )
    record.mark_redacted("Authorization", REDACTION_MARKER)
    assert record.redacted is True
    assert "Authorization" in record.redaction_markers
    payload = record.to_dict()
    assert payload["redacted"] is True
    restored = InteractionRecord.from_dict(payload)
    assert restored.redacted is True


def test_large_payload_without_pickle() -> None:
    big = {"blob": "x" * 50_000, "nested": {"items": list(range(1000))}}
    record = InteractionRecord.create(
        span_id="s1",
        name="bulk",
        kind=InteractionKind.CUSTOM,
        request=big,
        response={"size": len(big["blob"])},
    )
    payload = record.to_dict()
    assert "pickle" not in repr(payload).lower()
    restored = InteractionRecord.from_dict(payload)
    assert restored.request["blob"] == big["blob"]
    assert len(restored.request["nested"]["items"]) == 1000


def test_invalid_create() -> None:
    with pytest.raises(AgentReplayError, match="span_id"):
        InteractionRecord.create(span_id=" ", name="x", request={})
    with pytest.raises(AgentReplayError, match="name"):
        InteractionRecord.create(span_id="s", name=" ", request={})
