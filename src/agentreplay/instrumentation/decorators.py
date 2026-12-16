"""Function decorators that create spans from the active recorder (AR-040)."""

from __future__ import annotations

import functools
import inspect
import warnings
from collections.abc import Callable, Mapping
from typing import Any, ParamSpec, TypeVar, cast, overload

from agentreplay.core.context import get_current_trace
from agentreplay.core.recorder import Recorder
from agentreplay.core.span import SpanKind
from agentreplay.core.types import Status
from agentreplay.exceptions import InstrumentationError
from agentreplay.logging_utils import get_logger

__all__ = ["instrument", "span"]

_P = ParamSpec("_P")
_R = TypeVar("_R")
_logger = get_logger("instrumentation")


def _require_active_trace(*, on_missing: str) -> None:
    if get_current_trace() is not None:
        return
    message = "No active AgentReplay trace; instrumented call will not be recorded."
    if on_missing == "raise":
        raise InstrumentationError(message)
    if on_missing == "warn":
        warnings.warn(message, UserWarning, stacklevel=3)
        return
    raise InstrumentationError(
        f"Invalid on_missing policy {on_missing!r}; expected 'raise' or 'warn'."
    )


def _summarize_args(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    """Return a compact, non-secret-heavy summary of call arguments."""
    return {
        "args_len": len(args),
        "kwargs_keys": sorted(str(key) for key in kwargs),
    }


@overload
def instrument(
    func: Callable[_P, _R],
    /,
) -> Callable[_P, _R]: ...


@overload
def instrument(
    func: None = None,
    /,
    *,
    name: str | None = None,
    kind: SpanKind | str = SpanKind.CUSTOM,
    attributes: Mapping[str, Any] | None = None,
    recorder: Recorder | None = None,
    on_missing: str = "warn",
    record_args: bool = False,
) -> Callable[[Callable[_P, _R]], Callable[_P, _R]]: ...


def instrument(
    func: Callable[_P, _R] | None = None,
    /,
    *,
    name: str | None = None,
    kind: SpanKind | str = SpanKind.CUSTOM,
    attributes: Mapping[str, Any] | None = None,
    recorder: Recorder | None = None,
    on_missing: str = "warn",
    record_args: bool = False,
) -> Callable[_P, _R] | Callable[[Callable[_P, _R]], Callable[_P, _R]]:
    """Create a span around a sync function using the active trace context."""

    def decorator(target: Callable[_P, _R]) -> Callable[_P, _R]:
        span_name = name or target.__qualname__

        if inspect.iscoroutinefunction(target):

            @functools.wraps(target)
            async def async_wrapper(*args: _P.args, **kwargs: _P.kwargs) -> Any:
                _require_active_trace(on_missing=on_missing)
                trace = get_current_trace()
                if trace is None:
                    return await cast(Any, target)(*args, **kwargs)
                return await _run_instrumented_async(
                    cast(Any, target),
                    args,
                    kwargs,
                    trace=trace,
                    span_name=span_name,
                    kind=kind,
                    attributes=attributes,
                    record_args=record_args,
                    recorder=recorder,
                )

            return cast(Callable[_P, _R], async_wrapper)

        @functools.wraps(target)
        def sync_wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            _require_active_trace(on_missing=on_missing)
            trace = get_current_trace()
            if trace is None:
                return target(*args, **kwargs)
            return _run_instrumented_sync(
                target,
                args,
                kwargs,
                trace=trace,
                span_name=span_name,
                kind=kind,
                attributes=attributes,
                record_args=record_args,
                recorder=recorder,
            )

        return sync_wrapper

    if func is not None:
        return decorator(func)
    return decorator


def span(
    name: str | None = None,
    *,
    kind: SpanKind | str = SpanKind.CUSTOM,
    attributes: Mapping[str, Any] | None = None,
    on_missing: str = "warn",
    record_args: bool = False,
) -> Callable[[Callable[_P, _R]], Callable[_P, _R]]:
    """Alias for :func:`instrument` with an explicit span name."""
    return instrument(
        None,
        name=name,
        kind=kind,
        attributes=attributes,
        on_missing=on_missing,
        record_args=record_args,
    )


def _safe_output(value: Any) -> Any:
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, Mapping):
        return {"keys": sorted(str(key) for key in value)}
    if isinstance(value, list | tuple):
        return {"type": type(value).__name__, "len": len(value)}
    return {"type": type(value).__name__}


def _span_input(
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    *,
    record_args: bool,
) -> Any:
    if record_args:
        return {"args": list(args), "kwargs": dict(kwargs)}
    return _summarize_args(args, kwargs)


def _run_instrumented_sync(
    target: Callable[_P, _R],
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    *,
    trace: Any,
    span_name: str,
    kind: SpanKind | str,
    attributes: Mapping[str, Any] | None,
    record_args: bool,
    recorder: Recorder | None,
) -> _R:
    from agentreplay.core.context import attach_span, get_current_span, pop_span
    from agentreplay.core.span import Span

    if recorder is not None and recorder.active_trace is None:
        _logger.debug("instrument recorder has no active trace; using context trace")

    parent = get_current_span()
    span = Span.create(
        span_name,
        trace_id=trace.id,
        kind=kind,
        parent_span_id=None if parent is None else parent.id,
        attributes=attributes,
        input=_span_input(args, kwargs, record_args=record_args),
    )
    trace.add_span(span)
    attach_span(span)
    try:
        result = target(*args, **kwargs)
    except Exception as exc:
        if not span.finalized:
            span.record_error(str(exc), type=type(exc).__name__)
            span.end(status=Status.ERROR)
        pop_span()
        raise
    if not span.finalized:
        span.end(status=Status.OK, output=_safe_output(result))
    pop_span()
    return result


async def _run_instrumented_async(
    target: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
    *,
    trace: Any,
    span_name: str,
    kind: SpanKind | str,
    attributes: Mapping[str, Any] | None,
    record_args: bool,
    recorder: Recorder | None,
) -> Any:
    from agentreplay.core.context import attach_span, get_current_span, pop_span
    from agentreplay.core.span import Span

    if recorder is not None and recorder.active_trace is None:
        _logger.debug("instrument recorder has no active trace; using context trace")

    parent = get_current_span()
    span = Span.create(
        span_name,
        trace_id=trace.id,
        kind=kind,
        parent_span_id=None if parent is None else parent.id,
        attributes=attributes,
        input=_span_input(args, kwargs, record_args=record_args),
    )
    trace.add_span(span)
    attach_span(span)
    try:
        result = await target(*args, **kwargs)
    except Exception as exc:
        if not span.finalized:
            span.record_error(str(exc), type=type(exc).__name__)
            span.end(status=Status.ERROR)
        pop_span()
        raise
    if not span.finalized:
        span.end(status=Status.OK, output=_safe_output(result))
    pop_span()
    return result
