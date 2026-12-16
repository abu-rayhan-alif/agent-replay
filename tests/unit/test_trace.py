"""Unit tests for the Trace data model (AR-010)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from agentreplay import SCHEMA_VERSION, Trace, TraceStatus
from agentreplay.exceptions import AgentReplayError


def test_create_and_finalize_ok() -> None:
    trace = Trace.create("demo-run", attributes={"agent": "demo"})
    assert trace.id
    assert trace.name == "demo-run"
    assert trace.status is TraceStatus.UNSET
    assert trace.schema_version == SCHEMA_VERSION
    assert trace.finalized is False
    assert trace.ended_at is None

    trace.finalize()
    assert trace.finalized is True
    assert trace.status is TraceStatus.OK
    assert trace.ended_at is not None
    assert trace.ended_at >= trace.started_at


def test_finalize_preserves_error_status() -> None:
    trace = Trace.create("failed-run")
    trace.mark_error(attributes={"reason": "tool boom"})
    trace.finalize()
    assert trace.status is TraceStatus.ERROR
    assert trace.attributes["reason"] == "tool boom"


def test_finalize_with_explicit_status() -> None:
    trace = Trace.create("explicit")
    trace.finalize(status="error")
    assert trace.status is TraceStatus.ERROR


def test_cannot_mutate_after_finalize() -> None:
    trace = Trace.create("locked")
    trace.finalize()
    with pytest.raises(AgentReplayError, match="finalized"):
        trace.set_attribute("x", 1)
    with pytest.raises(AgentReplayError, match="finalized"):
        trace.add_span({"id": "s1"})
    with pytest.raises(AgentReplayError, match="finalized"):
        trace.finalize()


def test_empty_name_rejected() -> None:
    with pytest.raises(AgentReplayError, match="name"):
        Trace.create("   ")


def test_invalid_status_rejected() -> None:
    trace = Trace.create("status")
    with pytest.raises(AgentReplayError, match="Invalid status"):
        trace.finalize(status="nope")


def test_ended_before_started_rejected() -> None:
    started = datetime(2026, 1, 1, tzinfo=UTC)
    trace = Trace.create("time", started_at=started)
    with pytest.raises(AgentReplayError, match="ended_at"):
        trace.finalize(ended_at=started - timedelta(seconds=1))


def test_serialization_round_trip() -> None:
    trace = Trace.create("round-trip", attributes={"k": "v"})
    trace.add_span({"id": "span-1", "name": "tool"})
    trace.finalize(status=TraceStatus.OK)
    payload = trace.to_dict()

    restored = Trace.from_dict(payload)
    assert restored.id == trace.id
    assert restored.name == trace.name
    assert restored.status is TraceStatus.OK
    assert restored.attributes == {"k": "v"}
    assert restored.spans == [{"id": "span-1", "name": "tool"}]
    assert restored.schema_version == SCHEMA_VERSION
    assert restored.finalized is True
    assert restored.started_at == trace.started_at
    assert restored.ended_at == trace.ended_at
    assert "pickle" not in repr(payload).lower()


def test_from_dict_missing_required_key() -> None:
    with pytest.raises(AgentReplayError, match="missing required key"):
        Trace.from_dict({"name": "x"})


def test_span_with_to_dict_serializes() -> None:
    class FakeSpan:
        def to_dict(self) -> dict[str, str]:
            return {"id": "fake", "name": "llm"}

    trace = Trace.create("with-span")
    trace.add_span(FakeSpan())
    payload = trace.to_dict()
    assert payload["spans"] == [{"id": "fake", "name": "llm"}]


def test_invalid_span_type_on_serialize() -> None:
    trace = Trace.create("bad-span")
    trace.add_span(object())
    with pytest.raises(AgentReplayError, match="spans must be"):
        trace.to_dict()


def test_public_exports() -> None:
    import agentreplay

    assert "Trace" in agentreplay.__all__
    assert "TraceStatus" in agentreplay.__all__
    assert "SCHEMA_VERSION" in agentreplay.__all__
