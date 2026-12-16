"""High-level AgentReplay client (AR-023) with write-path redaction (AR-103)."""

from __future__ import annotations

import warnings
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from agentreplay.config import AgentReplayConfig
from agentreplay.core.recorder import Recorder
from agentreplay.core.span import Span, SpanKind
from agentreplay.core.trace import Trace
from agentreplay.exceptions import AgentReplayError, StorageError
from agentreplay.logging_utils import apply_config, get_logger
from agentreplay.security.redaction import RedactionPolicy, redact
from agentreplay.storage.base import ListFilter, StorageBackend, TraceSummary
from agentreplay.storage.filesystem import FilesystemStorage
from agentreplay.storage.memory import InMemoryStorage
from agentreplay.storage.serialize import loads_trace, trace_to_jsonable
from agentreplay.storage.sqlite import SQLiteStorage

__all__ = ["AgentReplay"]

_logger = get_logger("client")


class AgentReplay:
    """Record agent runs and optionally persist them via a storage backend."""

    def __init__(
        self,
        config: AgentReplayConfig | None = None,
        *,
        storage: StorageBackend | None = None,
        storage_backend: str = "sqlite",
        redaction_policy: RedactionPolicy | None = None,
    ) -> None:
        self.config = config or AgentReplayConfig.defaults()
        apply_config(self.config)
        self.recorder = Recorder()
        built = redaction_policy or self.config.build_redaction_policy()
        if not isinstance(built, RedactionPolicy):
            raise AgentReplayError("Invalid redaction policy configuration.")
        self._redaction_policy = built
        self.storage: StorageBackend = storage or self._default_storage(storage_backend)

    def _default_storage(self, backend: str) -> StorageBackend:
        name = backend.strip().lower()
        if name == "memory":
            return InMemoryStorage()
        if name == "filesystem":
            return FilesystemStorage(self.config.resolved_storage_dir)
        if name == "sqlite":
            return SQLiteStorage(self.config.resolved_sqlite_path)
        raise AgentReplayError(
            f"Unknown storage backend {backend!r}. Expected memory|filesystem|sqlite."
        )

    @contextmanager
    def trace(
        self,
        name: str,
        *,
        attributes: Mapping[str, Any] | None = None,
        persist: bool = True,
    ) -> Iterator[Trace]:
        """Record a trace and optionally persist it on exit (success or failure)."""
        caught: BaseException | None = None
        with self.recorder.trace(name, attributes=attributes) as trace:
            try:
                yield trace
            except BaseException as exc:
                # Recorder finalizes on context exit; persist after that.
                caught = exc
        if persist and trace.finalized:
            self.save_trace(trace)
        if caught is not None:
            raise caught

    @contextmanager
    def span(
        self,
        name: str,
        *,
        kind: SpanKind | str = SpanKind.CUSTOM,
        attributes: Mapping[str, Any] | None = None,
        input: Any | None = None,
    ) -> Iterator[Span]:
        with self.recorder.span(
            name, kind=kind, attributes=attributes, input=input
        ) as span:
            yield span

    def save_trace(self, trace: Trace) -> str:
        """Redact (when enabled) and persist a finalized trace."""
        if not trace.finalized:
            raise StorageError("Only finalized traces can be saved.")
        prepared = self._prepare_for_storage(trace)
        return self.storage.save_trace(prepared)

    def load_trace(self, trace_id: str) -> Trace:
        return self.storage.load_trace(trace_id)

    def list_traces(self, filters: ListFilter | None = None) -> list[TraceSummary]:
        return self.storage.list_traces(filters)

    def delete_trace(self, trace_id: str) -> None:
        self.storage.delete_trace(trace_id)

    def _prepare_for_storage(self, trace: Trace) -> Trace:
        policy = self._redaction_policy
        if not policy.enabled:
            if not self.config.redaction_enabled:
                warnings.warn(
                    "AgentReplay redaction is disabled; sensitive data may be persisted.",
                    UserWarning,
                    stacklevel=3,
                )
            return trace
        payload = trace_to_jsonable(trace)
        redacted_payload = redact(payload, policy)
        if not isinstance(redacted_payload, dict):
            raise StorageError("Redaction produced a non-mapping trace payload.")
        # Mark redaction on interactions when possible.
        interactions = redacted_payload.get("interactions", [])
        if isinstance(interactions, list):
            for item in interactions:
                if isinstance(item, dict):
                    item["redacted"] = True
        prepared = loads_trace(redacted_payload)
        _logger.debug("redacted trace %s for persistence", prepared.id)
        return prepared
