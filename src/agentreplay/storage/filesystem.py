"""Filesystem JSON storage backend (AR-032)."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from agentreplay.core.timeutil import parse_datetime
from agentreplay.core.trace import Trace
from agentreplay.core.types import Status, coerce_status
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import ListFilter, TraceSummary
from agentreplay.storage.memory import _matches
from agentreplay.storage.serialize import dumps_trace, loads_trace

__all__ = ["FilesystemStorage"]


class FilesystemStorage:
    """Persist traces as JSON files under a local root directory."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, trace_id: str) -> Path:
        safe = _safe_id(trace_id)
        path = (self.root / f"{safe}.json").resolve()
        if not str(path).startswith(str(self.root)):
            raise StorageError("Refusing path traversal outside storage root.")
        return path

    def save_trace(self, trace: Trace) -> str:
        if not trace.finalized:
            raise StorageError("Only finalized traces can be saved.")
        path = self._path_for(trace.id)
        payload = dumps_trace(trace)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".agentreplay-", suffix=".tmp", dir=self.root
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return trace.id

    def load_trace(self, trace_id: str) -> Trace:
        path = self._path_for(trace_id)
        if not path.is_file():
            raise StorageError(f"Trace not found: {trace_id!r}")
        return loads_trace(path.read_text(encoding="utf-8"))

    def list_traces(self, filters: ListFilter | None = None) -> list[TraceSummary]:
        summaries: list[TraceSummary] = []
        for path in self.root.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(data, dict):
                continue
            summary = TraceSummary(
                id=str(data["id"]),
                name=str(data["name"]),
                status=coerce_status(str(data.get("status", Status.UNSET))),
                started_at=parse_datetime(data["started_at"], field_name="started_at"),
                ended_at=(
                    None
                    if data.get("ended_at") is None
                    else parse_datetime(data["ended_at"], field_name="ended_at")
                ),
                schema_version=int(data.get("schema_version", 1)),
            )
            if _matches(summary, filters):
                summaries.append(summary)
        summaries.sort(key=lambda item: item.started_at, reverse=True)
        if filters and filters.limit is not None:
            return summaries[: max(0, filters.limit)]
        return summaries

    def delete_trace(self, trace_id: str) -> None:
        path = self._path_for(trace_id)
        if not path.is_file():
            raise StorageError(f"Trace not found: {trace_id!r}")
        path.unlink()


def _safe_id(trace_id: str) -> str:
    cleaned = trace_id.strip()
    if not cleaned or cleaned in {".", ".."} or "/" in cleaned or "\\" in cleaned:
        raise StorageError(f"Invalid trace id for filesystem storage: {trace_id!r}")
    if ".." in cleaned:
        raise StorageError(f"Invalid trace id for filesystem storage: {trace_id!r}")
    return cleaned
