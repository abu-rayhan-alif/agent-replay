"""Runtime mocking helpers that return recorded responses (AR-063)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, TypeVar, cast

from agentreplay.core.interaction import InteractionKind
from agentreplay.core.span import SpanKind
from agentreplay.exceptions import ReplayError
from agentreplay.logging_utils import get_logger
from agentreplay.replay.matching import compute_match_key
from agentreplay.replay.session import get_active_replay_session

__all__ = ["replay_external", "require_replay_response"]

_R = TypeVar("_R")
_logger = get_logger("replay.mock")


def require_replay_response(
    *,
    kind: InteractionKind | SpanKind | str,
    name: str,
    request: object,
    explicit_id: str | None = None,
    exclude_fields: Sequence[str] = (),
) -> Any:
    """Resolve a recorded response from the active session or raise ReplayError."""
    session = get_active_replay_session()
    if session is None:
        raise ReplayError(
            "No active ReplaySession; cannot resolve a recorded interaction."
        )
    match_key = compute_match_key(
        kind=kind,
        name=name,
        request=request,
        explicit_id=explicit_id,
        exclude_fields=exclude_fields,
    )
    record = session.resolve(match_key)
    _logger.debug("resolved replay response for %s", name)
    return record.response


def replay_external(
    live_fn: Callable[[], _R],
    *,
    kind: InteractionKind | SpanKind | str,
    name: str,
    request: object,
    explicit_id: str | None = None,
    exclude_fields: Sequence[str] = (),
) -> _R:
    """Return a recorded response when replaying; otherwise call ``live_fn``.

    In offline replay (default), missing recordings raise :class:`ReplayError`
    and ``live_fn`` is not invoked. When ``allow_live`` is enabled on the
    session, unresolved calls fall through to ``live_fn``.
    """
    session = get_active_replay_session()
    if session is None:
        return live_fn()
    match_key = compute_match_key(
        kind=kind,
        name=name,
        request=request,
        explicit_id=explicit_id,
        exclude_fields=exclude_fields,
    )
    try:
        record = session.resolve(match_key)
    except ReplayError:
        if session.allow_live:
            _logger.warning(
                "missing recording for %s; allow_live fallthrough to live call",
                name,
            )
            return live_fn()
        raise
    return cast(_R, record.response)
