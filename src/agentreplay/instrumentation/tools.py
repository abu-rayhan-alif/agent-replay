"""Tool wrapping that records InteractionRecords (AR-041) and honors replay."""

from __future__ import annotations

import functools
import inspect
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any, ParamSpec, TypeVar, cast

from agentreplay.core.context import get_current_span, get_current_trace
from agentreplay.core.interaction import InteractionKind, InteractionRecord
from agentreplay.core.span import Span, SpanKind
from agentreplay.core.types import Status
from agentreplay.exceptions import InstrumentationError, ReplayError
from agentreplay.logging_utils import get_logger
from agentreplay.replay.matching import compute_match_key, normalize_request

__all__ = ["wrap_tool"]

_P = ParamSpec("_P")
_R = TypeVar("_R")
_logger = get_logger("instrumentation.tools")


def wrap_tool(
    fn: Callable[_P, _R],
    *,
    name: str | None = None,
    kind: InteractionKind | SpanKind | str = InteractionKind.TOOL,
    match_id: str | None = None,
    exclude_fields: Sequence[str] = (),
    attributes: Mapping[str, Any] | None = None,
) -> Callable[_P, _R]:
    """Wrap a tool so calls are recorded, or served from an active replay session."""
    tool_name = (name or getattr(fn, "__name__", None) or "tool").strip()
    if not tool_name:
        raise InstrumentationError("wrap_tool requires a non-empty tool name.")

    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def async_wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            request = normalize_request(
                {"args": list(args), "kwargs": dict(kwargs)},
                exclude_fields=exclude_fields,
            )
            match_key = compute_match_key(
                kind=kind,
                name=tool_name,
                request=request,
                explicit_id=match_id,
                exclude_fields=exclude_fields,
            )
            replayed = _try_replay(match_key, tool_name=tool_name)
            if replayed is not None:
                return cast(_R, replayed)
            return cast(
                _R,
                await _record_async_call(
                    cast(Callable[..., Awaitable[Any]], fn),
                    args,
                    kwargs,
                    tool_name=tool_name,
                    kind=kind,
                    request=request,
                    match_key=match_key,
                    attributes=attributes,
                ),
            )

        return cast(Callable[_P, _R], async_wrapped)

    @functools.wraps(fn)
    def sync_wrapped(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        request = normalize_request(
            {"args": list(args), "kwargs": dict(kwargs)},
            exclude_fields=exclude_fields,
        )
        match_key = compute_match_key(
            kind=kind,
            name=tool_name,
            request=request,
            explicit_id=match_id,
            exclude_fields=exclude_fields,
        )
        replayed = _try_replay(match_key, tool_name=tool_name)
        if replayed is not None:
            return cast(_R, replayed)
        return _record_sync_call(
            fn,
            args,
            kwargs,
            tool_name=tool_name,
            kind=kind,
            request=request,
            match_key=match_key,
            attributes=attributes,
        )

    return sync_wrapped


def _try_replay(match_key: str, *, tool_name: str) -> Any | None:
    from agentreplay.replay.session import get_active_replay_session

    session = get_active_replay_session()
    if session is None:
        return None
    record = session.resolve(match_key)
    _logger.debug("replayed tool %s via %s", tool_name, match_key)
    return record.response


def _ensure_tool_span(
    *,
    tool_name: str,
    kind: InteractionKind | SpanKind | str,
    request: Any,
    attributes: Mapping[str, Any] | None,
) -> Span:
    trace = get_current_trace()
    if trace is None or trace.finalized:
        raise InstrumentationError(
            "wrap_tool requires an active open trace to record interactions."
        )
    existing = get_current_span()
    if existing is not None and not existing.finalized:
        return existing
    from agentreplay.core.context import attach_span

    span_kind: SpanKind | str = SpanKind.TOOL
    kind_token = str(kind).strip().lower()
    if kind_token == "llm":
        span_kind = SpanKind.LLM
    elif kind_token == "http":
        span_kind = SpanKind.CUSTOM
    span = Span.create(
        tool_name,
        trace_id=trace.id,
        kind=span_kind,
        parent_span_id=None if existing is None else existing.id,
        attributes=attributes,
        input=request,
    )
    trace.add_span(span)
    attach_span(span)
    return span


def _record_interaction(
    *,
    span: Span,
    tool_name: str,
    kind: InteractionKind | SpanKind | str,
    request: Any,
    response: Any,
    match_key: str,
    attributes: Mapping[str, Any] | None,
    error: BaseException | None = None,
) -> InteractionRecord:
    trace = get_current_trace()
    if trace is None:
        raise InstrumentationError("No active trace while recording tool interaction.")
    attrs = dict(attributes or {})
    if error is not None:
        attrs["error.type"] = type(error).__name__
        attrs["error.message"] = str(error)
    record = InteractionRecord.create(
        span_id=span.id,
        name=tool_name,
        request=request,
        response=response,
        kind=kind,
        match_key=match_key,
        attributes=attrs,
    )
    if error is not None:
        record.attributes.setdefault("status", "error")
    trace.add_interaction(record)
    return record


def _record_sync_call(
    fn: Callable[_P, _R],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    *,
    tool_name: str,
    kind: InteractionKind | SpanKind | str,
    request: Any,
    match_key: str,
    attributes: Mapping[str, Any] | None,
) -> _R:
    from agentreplay.core.context import pop_span

    owned_span = get_current_span() is None
    span = _ensure_tool_span(
        tool_name=tool_name, kind=kind, request=request, attributes=attributes
    )
    try:
        result = fn(*args, **kwargs)
    except Exception as exc:
        _record_interaction(
            span=span,
            tool_name=tool_name,
            kind=kind,
            request=request,
            response=None,
            match_key=match_key,
            attributes=attributes,
            error=exc,
        )
        if not span.finalized:
            span.record_error(str(exc), type=type(exc).__name__)
            span.end(status=Status.ERROR)
        if owned_span:
            pop_span()
        raise
    _record_interaction(
        span=span,
        tool_name=tool_name,
        kind=kind,
        request=request,
        response=result,
        match_key=match_key,
        attributes=attributes,
    )
    if owned_span and not span.finalized:
        span.end(status=Status.OK, output={"type": type(result).__name__})
        pop_span()
    return result


async def _record_async_call(
    fn: Callable[..., Awaitable[Any]],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    *,
    tool_name: str,
    kind: InteractionKind | SpanKind | str,
    request: Any,
    match_key: str,
    attributes: Mapping[str, Any] | None,
) -> Any:
    from agentreplay.core.context import pop_span

    owned_span = get_current_span() is None
    span = _ensure_tool_span(
        tool_name=tool_name, kind=kind, request=request, attributes=attributes
    )
    try:
        result = await fn(*args, **kwargs)
    except Exception as exc:
        _record_interaction(
            span=span,
            tool_name=tool_name,
            kind=kind,
            request=request,
            response=None,
            match_key=match_key,
            attributes=attributes,
            error=exc,
        )
        if not span.finalized:
            span.record_error(str(exc), type=type(exc).__name__)
            span.end(status=Status.ERROR)
        if owned_span:
            pop_span()
        raise
    _record_interaction(
        span=span,
        tool_name=tool_name,
        kind=kind,
        request=request,
        response=result,
        match_key=match_key,
        attributes=attributes,
    )
    if owned_span and not span.finalized:
        span.end(status=Status.OK, output={"type": type(result).__name__})
        pop_span()
    return result


def require_no_live_side_effect() -> None:
    """Raise if called during offline replay (helper for custom wrappers)."""
    from agentreplay.replay.session import get_active_replay_session

    session = get_active_replay_session()
    if session is not None and not session.allow_live:
        raise ReplayError(
            "Live side effect attempted during offline replay. "
            "Use recorded interactions or set allow_live=True explicitly."
        )
