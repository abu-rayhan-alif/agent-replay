"""Vendor-agnostic LLM call recording helper (AR-042)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agentreplay.core.context import (
    attach_span,
    get_current_span,
    get_current_trace,
    pop_span,
)
from agentreplay.core.interaction import InteractionKind, InteractionRecord
from agentreplay.core.recorder import Recorder
from agentreplay.core.span import Span, SpanKind
from agentreplay.core.types import Status
from agentreplay.exceptions import InstrumentationError
from agentreplay.logging_utils import get_logger
from agentreplay.replay.matching import compute_match_key
from agentreplay.replay.session import get_active_replay_session

__all__ = ["record_llm_call"]

_logger = get_logger("instrumentation.llm")


def record_llm_call(
    *,
    name: str = "llm.call",
    request: Mapping[str, Any] | None = None,
    response: Mapping[str, Any] | object | None = None,
    model: str | None = None,
    usage: Mapping[str, Any] | None = None,
    match_id: str | None = None,
    attributes: Mapping[str, Any] | None = None,
    recorder: Recorder | None = None,
) -> Any:
    """Record or replay a vendor-agnostic LLM request/response pair.

    When a :class:`~agentreplay.replay.session.ReplaySession` is active, returns
    the recorded response and does not call a live provider. Otherwise opens an
    LLM span, stores an interaction, and returns ``response``.
    """
    cleaned = name.strip() or "llm.call"
    request_payload: dict[str, Any] = dict(request or {})
    if model is not None:
        request_payload.setdefault("model", model)

    match_key = compute_match_key(
        kind=InteractionKind.LLM,
        name=cleaned,
        request=request_payload,
        explicit_id=match_id,
    )

    session = get_active_replay_session()
    if session is not None:
        record = session.resolve(match_key)
        _logger.debug("replayed llm call %s", cleaned)
        return record.response

    trace = get_current_trace()
    if (trace is None or trace.finalized) and recorder is not None:
        trace = recorder.active_trace
    if trace is None or trace.finalized:
        raise InstrumentationError(
            "record_llm_call requires an active open trace "
            "(or an active ReplaySession)."
        )

    attrs: dict[str, Any] = dict(attributes or {})
    if model is not None:
        attrs["llm.model"] = model
    if usage is not None:
        attrs["llm.usage"] = dict(usage)

    parent = get_current_span()
    span = Span.create(
        cleaned,
        trace_id=trace.id,
        kind=SpanKind.LLM,
        parent_span_id=None if parent is None else parent.id,
        attributes=attrs,
        input=request_payload,
    )
    trace.add_span(span)
    attach_span(span)
    try:
        record = InteractionRecord.create(
            span_id=span.id,
            name=cleaned,
            request=request_payload,
            response=response,
            kind=InteractionKind.LLM,
            match_key=match_key,
            attributes=attrs,
        )
        trace.add_interaction(record)
        span.end(status=Status.OK, output={"type": type(response).__name__})
    except Exception as exc:
        if not span.finalized:
            span.record_error(str(exc), type=type(exc).__name__)
            span.end(status=Status.ERROR)
        raise
    finally:
        pop_span()
    return response
