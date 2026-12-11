"""Recorder lifecycle for traces, spans, and interactions (AR-021, AR-022)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime
from typing import Any

from agentreplay.core.context import (
    attach_span,
    attach_trace,
    get_current_span,
    get_current_trace,
    pop_span,
    reset_context,
)
from agentreplay.core.interaction import InteractionKind, InteractionRecord
from agentreplay.core.span import Span, SpanKind
from agentreplay.core.trace import Trace
from agentreplay.core.types import Status
from agentreplay.exceptions import AgentReplayError
from agentreplay.logging_utils import get_logger

__all__ = ["Recorder"]

_logger = get_logger("recorder")


class Recorder:
    """In-process recorder coordinating Trace/Span lifecycle and context."""

    def __init__(self) -> None:
        self._active_trace: Trace | None = None

    @property
    def active_trace(self) -> Trace | None:
        return self._active_trace or get_current_trace()

    def start_trace(
        self,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
        trace_id: str | None = None,
    ) -> Trace:
        if self._active_trace is not None and not self._active_trace.finalized:
            raise AgentReplayError("A trace is already active on this recorder.")
        trace = Trace.create(name, attributes=attributes, trace_id=trace_id)
        self._active_trace = trace
        attach_trace(trace)
        attach_span(None)
        _logger.debug("started trace %s", trace.id)
        return trace

    def end_trace(
        self,
        *,
        status: Status | str | None = None,
        ended_at: datetime | None = None,
    ) -> Trace:
        trace = self._require_trace()
        while get_current_span() is not None:
            self.end_span()
        if not trace.finalized:
            trace.finalize(status=status, ended_at=ended_at)
        self._active_trace = None
        attach_span(None)
        attach_trace(None)
        return trace

    @contextmanager
    def trace(
        self,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
    ) -> Iterator[Trace]:
        trace = self.start_trace(name, attributes=attributes)
        try:
            yield trace
        except Exception as exc:
            if not trace.finalized:
                trace.mark_error(attributes={"error.message": str(exc)})
                self.end_trace(status=Status.ERROR)
            raise
        else:
            if not trace.finalized:
                self.end_trace()

    def start_span(
        self,
        name: str,
        *,
        kind: SpanKind | str = SpanKind.CUSTOM,
        attributes: Mapping[str, Any] | None = None,
        input: Any | None = None,
    ) -> Span:
        trace = self._require_trace()
        parent = get_current_span()
        span = Span.create(
            name,
            trace_id=trace.id,
            kind=kind,
            parent_span_id=None if parent is None else parent.id,
            attributes=attributes,
            input=input,
        )
        trace.add_span(span)
        attach_span(span)
        return span

    def end_span(
        self,
        *,
        status: Status | str | None = None,
        output: Any | None = None,
    ) -> Span:
        span = get_current_span()
        if span is None:
            raise AgentReplayError("No active span to end.")
        if not span.finalized:
            span.end(status=status, output=output)
        popped = pop_span()
        if popped is not None and popped.id != span.id:
            raise AgentReplayError("Span stack desynchronized while ending span.")
        return span

    @contextmanager
    def span(
        self,
        name: str,
        *,
        kind: SpanKind | str = SpanKind.CUSTOM,
        attributes: Mapping[str, Any] | None = None,
        input: Any | None = None,
    ) -> Iterator[Span]:
        span = self.start_span(name, kind=kind, attributes=attributes, input=input)
        try:
            yield span
        except Exception as exc:
            if not span.finalized:
                span.record_error(str(exc), type=type(exc).__name__)
                self.end_span(status=Status.ERROR)
            raise
        else:
            if not span.finalized:
                self.end_span()

    def record_interaction(
        self,
        name: str,
        *,
        request: Any,
        response: Any = None,
        kind: InteractionKind | SpanKind | str = InteractionKind.TOOL,
        attributes: Mapping[str, Any] | None = None,
    ) -> InteractionRecord:
        trace = self._require_trace()
        span = get_current_span()
        if span is None:
            raise AgentReplayError(
                "record_interaction requires an active span context."
            )
        record = InteractionRecord.create(
            span_id=span.id,
            name=name,
            request=request,
            response=response,
            kind=kind,
            attributes=attributes,
        )
        trace.add_interaction(record)
        return record

    def _require_trace(self) -> Trace:
        trace = self.active_trace
        if trace is None or trace.finalized:
            raise AgentReplayError("No active open trace on this recorder.")
        return trace

    def reset(self) -> None:
        """Clear recorder and context state (tests)."""
        self._active_trace = None
        reset_context()
