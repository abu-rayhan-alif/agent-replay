"""Tests for contextvars context management (AR-020)."""

from __future__ import annotations

from agentreplay.core.context import (
    attach_span,
    attach_trace,
    get_current_span,
    get_current_trace,
    get_span_stack,
    pop_span,
    reset_context,
)
from agentreplay.core.span import Span
from agentreplay.core.trace import Trace


def setup_function() -> None:
    reset_context()


def teardown_function() -> None:
    reset_context()


def test_nested_spans_resolve_current() -> None:
    trace = Trace.create("t")
    attach_trace(trace)
    outer = Span.create("outer", trace_id=trace.id)
    inner = Span.create("inner", trace_id=trace.id, parent_span_id=outer.id)
    attach_span(outer)
    attach_span(inner)
    assert get_current_trace() is trace
    assert get_current_span() is inner
    assert get_span_stack() == (outer, inner)
    assert pop_span() is inner
    assert get_current_span() is outer
    assert pop_span() is outer
    assert get_current_span() is None


def test_reset_clears_context() -> None:
    trace = Trace.create("t")
    attach_trace(trace)
    attach_span(Span.create("s", trace_id=trace.id))
    reset_context()
    assert get_current_trace() is None
    assert get_current_span() is None
    assert get_span_stack() == ()
