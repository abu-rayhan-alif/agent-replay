"""Storage backend protocol and shared listing types (AR-030)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from agentreplay.core.schema import (
    CURRENT_SCHEMA_VERSION,
    SCHEMA_VERSION,
    SUPPORTED_SCHEMA_VERSIONS,
    validate_schema_version,
)
from agentreplay.core.trace import Trace
from agentreplay.core.types import Status

__all__ = [
    "CURRENT_SCHEMA_VERSION",
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "ListFilter",
    "StorageBackend",
    "TraceSummary",
    "validate_schema_version",
]


@dataclass(slots=True)
class TraceSummary:
    """Lightweight listing row for stored traces."""

    id: str
    name: str
    status: Status
    started_at: datetime
    ended_at: datetime | None
    schema_version: int


@dataclass(slots=True)
class ListFilter:
    """Optional filters for :meth:`StorageBackend.list_traces` (AR-035)."""

    status: Status | str | None = None
    name_prefix: str | None = None
    started_after: datetime | None = None
    started_before: datetime | None = None
    limit: int | None = None


@runtime_checkable
class StorageBackend(Protocol):
    """Local-first persistence interface for traces (no network required)."""

    def save_trace(self, trace: Trace) -> str:
        """Persist ``trace`` and return its id."""

    def load_trace(self, trace_id: str) -> Trace:
        """Load a trace by id."""

    def list_traces(self, filters: ListFilter | None = None) -> list[TraceSummary]:
        """List trace summaries, newest first by default."""

    def delete_trace(self, trace_id: str) -> None:
        """Delete a trace by id."""
