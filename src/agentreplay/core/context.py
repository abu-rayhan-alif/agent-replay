"""Context propagation for the active trace and span (AR-020).

Uses :mod:`contextvars` so nested instrumentation can discover the current
trace/span without explicit parameter plumbing. Contextvars are task-local
under ``asyncio``; cross-thread isolation requires separate contexts per thread
(documented in docs).
"""

from __future__ import annotations

from contextvars import ContextVar, Token

from agentreplay.core.span import Span
from agentreplay.core.trace import Trace

__all__ = [
    "attach_span",
    "attach_trace",
    "detach_span",
    "get_current_span",
    "get_current_trace",
    "get_span_stack",
    "pop_span",
    "reset_context",
]

_current_trace: ContextVar[Trace | None] = ContextVar(
    "agentreplay_current_trace", default=None
)
_current_span: ContextVar[Span | None] = ContextVar(
    "agentreplay_current_span", default=None
)
_span_stack: ContextVar[tuple[Span, ...]] = ContextVar(
    "agentreplay_span_stack", default=()
)


def get_current_trace() -> Trace | None:
    """Return the active trace for this context, if any."""
    return _current_trace.get()


def get_current_span() -> Span | None:
    """Return the active (innermost) span for this context, if any."""
    return _current_span.get()


def get_span_stack() -> tuple[Span, ...]:
    """Return the nested span stack (outermost first)."""
    return _span_stack.get()


def attach_trace(trace: Trace | None) -> Token[Trace | None]:
    """Set the active trace; returns a token for :meth:`ContextVar.reset`."""
    return _current_trace.set(trace)


def attach_span(
    span: Span | None,
) -> tuple[Token[Span | None], Token[tuple[Span, ...]]]:
    """Push ``span`` as current (or clear when ``None``).

    Returns tokens ``(span_token, stack_token)`` for restoration.
    """
    stack = _span_stack.get()
    if span is None:
        stack_token = _span_stack.set(())
        span_token = _current_span.set(None)
        return span_token, stack_token
    stack_token = _span_stack.set((*stack, span))
    span_token = _current_span.set(span)
    return span_token, stack_token


def detach_span(
    span_token: Token[Span | None],
    stack_token: Token[tuple[Span, ...]],
) -> None:
    """Restore span context using tokens from :func:`attach_span`."""
    _current_span.reset(span_token)
    _span_stack.reset(stack_token)


def pop_span() -> Span | None:
    """Pop the current span and restore its parent (if any)."""
    stack = _span_stack.get()
    if not stack:
        _current_span.set(None)
        return None
    current = stack[-1]
    parent_stack = stack[:-1]
    _span_stack.set(parent_stack)
    _current_span.set(parent_stack[-1] if parent_stack else None)
    return current


def reset_context() -> None:
    """Clear trace/span context (tests and cleanup)."""
    _current_trace.set(None)
    _current_span.set(None)
    _span_stack.set(())
