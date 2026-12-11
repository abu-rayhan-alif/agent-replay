"""In-memory storage backend for tests (AR-030)."""

from __future__ import annotations

from agentreplay.core.trace import Trace
from agentreplay.core.types import Status, coerce_status
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import ListFilter, TraceSummary
from agentreplay.storage.serialize import loads_trace, trace_to_jsonable

__all__ = ["InMemoryStorage"]


class InMemoryStorage:
    """Process-local StorageBackend implementation."""

    def __init__(self) -> None:
        self._traces: dict[str, dict[str, object]] = {}

    def save_trace(self, trace: Trace) -> str:
        if not trace.finalized:
            raise StorageError("Only finalized traces can be saved.")
        payload = trace_to_jsonable(trace)
        self._traces[trace.id] = payload
        return trace.id

    def load_trace(self, trace_id: str) -> Trace:
        try:
            payload = self._traces[trace_id]
        except KeyError as exc:
            raise StorageError(f"Trace not found: {trace_id!r}") from exc
        return loads_trace(payload)

    def list_traces(self, filters: ListFilter | None = None) -> list[TraceSummary]:
        summaries: list[TraceSummary] = []
        for payload in self._traces.values():
            summary = _summary_from_payload(payload)
            if _matches(summary, filters):
                summaries.append(summary)
        summaries.sort(key=lambda item: item.started_at, reverse=True)
        if filters and filters.limit is not None:
            return summaries[: max(0, filters.limit)]
        return summaries

    def delete_trace(self, trace_id: str) -> None:
        if trace_id not in self._traces:
            raise StorageError(f"Trace not found: {trace_id!r}")
        del self._traces[trace_id]


def _summary_from_payload(payload: dict[str, object]) -> TraceSummary:
    ended = payload.get("ended_at")
    from agentreplay.core.timeutil import parse_datetime

    return TraceSummary(
        id=str(payload["id"]),
        name=str(payload["name"]),
        status=coerce_status(str(payload.get("status", Status.UNSET))),
        started_at=parse_datetime(payload["started_at"], field_name="started_at"),
        ended_at=(
            None if ended is None else parse_datetime(ended, field_name="ended_at")
        ),
        schema_version=int(str(payload.get("schema_version", 1))),
    )


def _matches(summary: TraceSummary, filters: ListFilter | None) -> bool:
    if filters is None:
        return True
    if filters.status is not None and summary.status != coerce_status(filters.status):
        return False
    prefix = filters.name_prefix
    if prefix and not summary.name.startswith(prefix):
        return False
    if filters.started_after is not None and summary.started_at < filters.started_after:
        return False
    return not (
        filters.started_before is not None
        and summary.started_at >= filters.started_before
    )
