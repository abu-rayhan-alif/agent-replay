"""Unit tests for the Span data model (AR-011)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from agentreplay import (
    Span,
    SpanError,
    SpanEvent,
    SpanKind,
    SpanStatus,
    Trace,
)
from agentreplay.exceptions import AgentReplayError


def test_create_and_end_ok() -> None:
    span = Span.create("llm.call", trace_id="trace-1", kind=SpanKind.LLM)
    assert span.id
    assert span.trace_id == "trace-1"
    assert span.parent_span_id is None
    assert span.kind is SpanKind.LLM
    assert span.status is SpanStatus.UNSET
    assert span.finalized is False

    span.set_input({"prompt": "hi"})
    span.set_output({"text": "hello"})
    span.end()
    assert span.finalized is True
    assert span.status is SpanStatus.OK
    assert span.ended_at is not None
    assert span.input == {"prompt": "hi"}
    assert span.output == {"text": "hello"}


def test_parent_child_ids_retained() -> None:
    parent = Span.create("parent", trace_id="t1", kind="chain")
    child = Span.create(
        "child",
        trace_id="t1",
        kind=SpanKind.TOOL,
        parent_span_id=parent.id,
    )
    assert child.parent_span_id == parent.id
    assert child.trace_id == parent.trace_id

    parent.end()
    child.end(status=SpanStatus.OK)
    restored = Span.from_dict(child.to_dict())
    assert restored.parent_span_id == parent.id
    assert restored.trace_id == "t1"


def test_record_error_and_end() -> None:
    span = Span.create("tool.x", trace_id="t1", kind=SpanKind.TOOL)
    span.record_error(
        "boom",
        type="RuntimeError",
        stacktrace="traceback...",
        attributes={"code": 500},
    )
    assert span.status is SpanStatus.ERROR
    assert span.error is not None
    assert span.error.message == "boom"
    assert span.error.type == "RuntimeError"
    assert span.attributes["code"] == 500
    span.end()
    assert span.status is SpanStatus.ERROR


def test_events_round_trip() -> None:
    span = Span.create("retrieval", trace_id="t1", kind=SpanKind.RETRIEVAL)
    span.add_event("cache_miss", attributes={"key": "docs"})
    span.end(output=["doc-1"])
    payload = span.to_dict()
    restored = Span.from_dict(payload)
    assert len(restored.events) == 1
    assert isinstance(restored.events[0], SpanEvent)
    assert restored.events[0].name == "cache_miss"
    assert restored.events[0].attributes == {"key": "docs"}
    assert restored.output == ["doc-1"]


def test_serialization_round_trip_full() -> None:
    span = Span.create(
        "full",
        trace_id="trace-xyz",
        kind="custom",
        parent_span_id="parent-1",
        attributes={"a": 1},
        input={"q": "x"},
    )
    span.add_event("step")
    span.record_error("failed", type="ValueError")
    span.end(output=None)
    restored = Span.from_dict(span.to_dict())
    assert restored.id == span.id
    assert restored.trace_id == span.trace_id
    assert restored.parent_span_id == "parent-1"
    assert restored.kind is SpanKind.CUSTOM
    assert restored.status is SpanStatus.ERROR
    assert restored.attributes == {"a": 1}
    assert restored.input == {"q": "x"}
    assert restored.error == SpanError(
        message="failed", type="ValueError", stacktrace=None
    )
    assert restored.finalized is True


def test_cannot_mutate_after_end() -> None:
    span = Span.create("locked", trace_id="t1")
    span.end()
    with pytest.raises(AgentReplayError, match="finalized"):
        span.set_attribute("x", 1)
    with pytest.raises(AgentReplayError, match="finalized"):
        span.add_event("x")
    with pytest.raises(AgentReplayError, match="finalized"):
        span.end()


def test_invalid_kind_and_empty_name() -> None:
    with pytest.raises(AgentReplayError, match="name"):
        Span.create("  ", trace_id="t1")
    with pytest.raises(AgentReplayError, match="trace_id"):
        Span.create("x", trace_id="  ")
    with pytest.raises(AgentReplayError, match="Invalid span kind"):
        Span.create("x", trace_id="t1", kind="magic")


def test_ended_before_started_rejected() -> None:
    started = datetime(2026, 1, 1, tzinfo=UTC)
    span = Span.create("time", trace_id="t1", started_at=started)
    with pytest.raises(AgentReplayError, match="ended_at"):
        span.end(ended_at=started - timedelta(seconds=1))


def test_from_dict_missing_key() -> None:
    with pytest.raises(AgentReplayError, match="missing required key"):
        Span.from_dict({"id": "s1", "name": "x"})


def test_trace_integration_round_trip_with_spans() -> None:
    trace = Trace.create("agent-run")
    root = Span.create("root", trace_id=trace.id, kind=SpanKind.CHAIN)
    child = Span.create(
        "tool",
        trace_id=trace.id,
        kind=SpanKind.TOOL,
        parent_span_id=root.id,
        input={"arg": 1},
    )
    child.end(output={"ok": True})
    root.end()
    trace.add_span(root)
    trace.add_span(child)
    trace.finalize()

    restored = Trace.from_dict(trace.to_dict())
    assert len(restored.spans) == 2
    assert isinstance(restored.spans[0], Span)
    assert isinstance(restored.spans[1], Span)
    assert restored.spans[0].name == "root"
    assert restored.spans[1].parent_span_id == root.id
    assert restored.spans[1].output == {"ok": True}
    assert restored.schema_version == trace.schema_version


def test_trace_still_accepts_partial_span_dicts() -> None:
    """Backward compatible with incomplete span mappings used in early tests."""
    trace = Trace.create("compat")
    trace.add_span({"id": "span-1", "name": "tool"})
    trace.finalize()
    restored = Trace.from_dict(trace.to_dict())
    assert restored.spans == [{"id": "span-1", "name": "tool"}]


def test_public_exports() -> None:
    import agentreplay

    for name in ("Span", "SpanKind", "SpanStatus", "SpanEvent", "SpanError"):
        assert name in agentreplay.__all__
