"""Unit tests for shared core types (AR-012)."""

from __future__ import annotations

import pytest

from agentreplay import Event, SpanKind, Status
from agentreplay.core.types import (
    ATTR_LLM_MODEL,
    RESERVED_ATTRIBUTE_KEYS,
    coerce_span_kind,
    coerce_status,
)
from agentreplay.exceptions import AgentReplayError


def test_status_and_kind_values() -> None:
    assert set(Status) == {Status.UNSET, Status.OK, Status.ERROR}
    assert SpanKind.LLM.value == "llm"
    assert coerce_status("OK") is Status.OK
    assert coerce_span_kind("Tool") is SpanKind.TOOL


def test_invalid_status_and_kind_rejected() -> None:
    with pytest.raises(AgentReplayError, match="Invalid status"):
        coerce_status("nope")
    with pytest.raises(AgentReplayError, match="Invalid span kind"):
        coerce_span_kind("magic")


def test_event_round_trip() -> None:
    event = Event.create("step", attributes={"n": 1})
    restored = Event.from_dict(event.to_dict())
    assert restored.name == "step"
    assert restored.attributes == {"n": 1}


def test_aliases_match_canonical_types() -> None:
    from agentreplay import SpanEvent, SpanStatus, TraceStatus

    assert TraceStatus is Status
    assert SpanStatus is Status
    assert SpanEvent is Event


def test_reserved_attribute_keys_documented() -> None:
    assert ATTR_LLM_MODEL in RESERVED_ATTRIBUTE_KEYS
    assert all(key.startswith("agentreplay.") for key in RESERVED_ATTRIBUTE_KEYS)
