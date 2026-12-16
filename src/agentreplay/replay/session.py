"""ReplaySession API for offline re-execution against recorded traces (AR-060)."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any

from agentreplay.core.interaction import InteractionKind, InteractionRecord
from agentreplay.core.span import SpanKind
from agentreplay.core.trace import Trace
from agentreplay.exceptions import ReplayError, StorageError
from agentreplay.logging_utils import get_logger
from agentreplay.replay.catalog import DuplicateMatchKeyPolicy, InteractionCatalog
from agentreplay.replay.guard import offline_network_guard, warn_allow_live
from agentreplay.replay.matching import compute_match_key
from agentreplay.replay.result import ReplayResult
from agentreplay.storage.base import StorageBackend

__all__ = [
    "ReplaySession",
    "get_active_replay_session",
    "reset_active_replay_session",
]

_logger = get_logger("replay.session")
_active_session: ContextVar[ReplaySession | None] = ContextVar(
    "agentreplay_active_replay_session", default=None
)


def get_active_replay_session() -> ReplaySession | None:
    """Return the replay session bound to the current context, if any."""
    return _active_session.get()


def reset_active_replay_session() -> None:
    """Clear the active replay session (tests)."""
    _active_session.set(None)


class ReplaySession:
    """Serve recorded interactions for a Trace under strict offline defaults."""

    def __init__(
        self,
        trace: Trace,
        *,
        allow_live: bool = False,
        duplicate_policy: DuplicateMatchKeyPolicy | None = None,
        require_exhausted: bool = False,
    ) -> None:
        if not trace.finalized and not trace.interactions:
            # Allow finalized or interaction-bearing traces; prefer finalized.
            pass
        self.trace = trace
        self.allow_live = allow_live
        self.require_exhausted = require_exhausted
        self.catalog = InteractionCatalog.from_trace(
            trace, policy=duplicate_policy or DuplicateMatchKeyPolicy()
        )
        self._errors: list[str] = []
        self._started_monotonic: float | None = None
        self._finished = False
        self._result: ReplayResult | None = None
        self._token: Token[ReplaySession | None] | None = None
        self._guard_cm: Any = None

    @classmethod
    def from_trace(
        cls,
        trace: Trace,
        *,
        allow_live: bool = False,
        duplicate_policy: DuplicateMatchKeyPolicy | None = None,
        require_exhausted: bool = False,
    ) -> ReplaySession:
        return cls(
            trace,
            allow_live=allow_live,
            duplicate_policy=duplicate_policy,
            require_exhausted=require_exhausted,
        )

    @classmethod
    def from_storage(
        cls,
        storage: StorageBackend,
        trace_id: str,
        *,
        allow_live: bool = False,
        duplicate_policy: DuplicateMatchKeyPolicy | None = None,
        require_exhausted: bool = False,
    ) -> ReplaySession:
        try:
            trace = storage.load_trace(trace_id)
        except StorageError as exc:
            raise ReplayError(f"Failed to load trace for replay: {exc}") from exc
        return cls.from_trace(
            trace,
            allow_live=allow_live,
            duplicate_policy=duplicate_policy,
            require_exhausted=require_exhausted,
        )

    def start(self) -> ReplaySession:
        """Activate this session in the current context and enable the offline guard."""
        if self._finished:
            raise ReplayError("ReplaySession has already finished.")
        if get_active_replay_session() is not None:
            raise ReplayError("A ReplaySession is already active in this context.")
        if self.allow_live:
            warn_allow_live()
        self._started_monotonic = time.perf_counter()
        self._token = _active_session.set(self)
        self._guard_cm = offline_network_guard(enabled=not self.allow_live)
        self._guard_cm.__enter__()
        _logger.debug(
            "started replay session for trace %s (interactions=%s)",
            self.trace.id,
            len(self.catalog),
        )
        return self

    def resolve(self, match_key: str) -> InteractionRecord:
        """Consume and return the next recorded interaction for ``match_key``."""
        self._ensure_active()
        try:
            return self.catalog.consume(match_key)
        except ReplayError as exc:
            self._errors.append(str(exc))
            raise

    def resolve_call(
        self,
        *,
        kind: InteractionKind | SpanKind | str,
        name: str,
        request: object,
        explicit_id: str | None = None,
    ) -> InteractionRecord:
        """Resolve by computing a match key from call metadata."""
        match_key = compute_match_key(
            kind=kind, name=name, request=request, explicit_id=explicit_id
        )
        return self.resolve(match_key)

    def finish(self) -> ReplayResult:
        """Deactivate the session and return a :class:`ReplayResult`."""
        if self._finished and self._result is not None:
            return self._result
        duration_ms: float | None = None
        if self._started_monotonic is not None:
            duration_ms = (time.perf_counter() - self._started_monotonic) * 1000.0
        unused = self.catalog.remaining_records()
        unused_keys = [record.match_key for record in unused]
        missing_keys = list(self.catalog.missing_keys)
        matched_keys = list(self.catalog.consumed_keys)
        errors = list(self._errors)
        if self.require_exhausted and unused_keys:
            message = f"Replay left {len(unused_keys)} unused recorded interaction(s)."
            errors.append(message)
        success = not missing_keys and not errors
        result = ReplayResult(
            success=success,
            matched=len(matched_keys),
            missing=len(missing_keys),
            extra=len(unused_keys),
            errors=errors,
            matched_keys=matched_keys,
            missing_keys=missing_keys,
            unused_keys=unused_keys,
            duration_ms=duration_ms,
            trace_id=self.trace.id,
            allow_live=self.allow_live,
        )
        self._teardown()
        self._finished = True
        self._result = result
        return result

    @property
    def result(self) -> ReplayResult | None:
        return self._result

    def __enter__(self) -> ReplaySession:
        return self.start()

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if exc is not None and isinstance(exc, BaseException):
            self._errors.append(f"{type(exc).__name__}: {exc}")
        self.finish()

    def _ensure_active(self) -> None:
        if self._finished:
            raise ReplayError("ReplaySession is finished.")
        if get_active_replay_session() is not self:
            raise ReplayError("ReplaySession is not the active session.")

    def _teardown(self) -> None:
        if self._guard_cm is not None:
            self._guard_cm.__exit__(None, None, None)
            self._guard_cm = None
        if self._token is not None:
            _active_session.reset(self._token)
            self._token = None


@contextmanager
def replay_trace(
    trace: Trace,
    *,
    allow_live: bool = False,
    require_exhausted: bool = False,
) -> Iterator[ReplaySession]:
    """Context manager helper around :class:`ReplaySession`."""
    session = ReplaySession.from_trace(
        trace, allow_live=allow_live, require_exhausted=require_exhausted
    )
    with session:
        yield session
