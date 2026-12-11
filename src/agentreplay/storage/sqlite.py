"""SQLite storage backend (AR-034)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from agentreplay.core.timeutil import parse_datetime
from agentreplay.core.trace import Trace
from agentreplay.core.types import coerce_status
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import ListFilter, TraceSummary
from agentreplay.storage.memory import _matches
from agentreplay.storage.serialize import dumps_trace, loads_trace, trace_to_jsonable
from agentreplay.storage.sqlite_schema import migrate

__all__ = ["SQLiteStorage"]


class SQLiteStorage:
    """Persist traces in a local SQLite database."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            migrate(connection)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def save_trace(self, trace: Trace) -> str:
        if not trace.finalized:
            raise StorageError("Only finalized traces can be saved.")
        payload = trace_to_jsonable(trace)
        payload_text = dumps_trace(trace)
        try:
            with self._connection() as connection:
                migrate(connection)
                connection.execute("DELETE FROM spans WHERE trace_id = ?", (trace.id,))
                connection.execute(
                    "DELETE FROM interactions WHERE trace_id = ?", (trace.id,)
                )
                connection.execute(
                    """
                    INSERT INTO traces(id, name, status, started_at, ended_at,
                                       schema_version, payload)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name,
                        status=excluded.status,
                        started_at=excluded.started_at,
                        ended_at=excluded.ended_at,
                        schema_version=excluded.schema_version,
                        payload=excluded.payload
                    """,
                    (
                        trace.id,
                        trace.name,
                        str(trace.status),
                        trace.started_at.isoformat(),
                        None if trace.ended_at is None else trace.ended_at.isoformat(),
                        trace.schema_version,
                        payload_text,
                    ),
                )
                for span in payload.get("spans", []):
                    if not isinstance(span, dict):
                        continue
                    connection.execute(
                        """
                        INSERT OR REPLACE INTO spans(
                            id, trace_id, parent_span_id, name, kind, status,
                            started_at, ended_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            span.get("id"),
                            trace.id,
                            span.get("parent_span_id"),
                            span.get("name"),
                            span.get("kind"),
                            span.get("status"),
                            span.get("started_at"),
                            span.get("ended_at"),
                        ),
                    )
                for item in payload.get("interactions", []):
                    if not isinstance(item, dict):
                        continue
                    connection.execute(
                        """
                        INSERT OR REPLACE INTO interactions(
                            id, trace_id, span_id, kind, name, match_key, recorded_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item.get("id"),
                            trace.id,
                            item.get("span_id"),
                            item.get("kind"),
                            item.get("name"),
                            item.get("match_key"),
                            item.get("recorded_at"),
                        ),
                    )
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to save trace: {exc}") from exc
        return trace.id

    def load_trace(self, trace_id: str) -> Trace:
        try:
            with self._connection() as connection:
                migrate(connection)
                row = connection.execute(
                    "SELECT payload FROM traces WHERE id = ?", (trace_id,)
                ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to load trace: {exc}") from exc
        if row is None:
            raise StorageError(f"Trace not found: {trace_id!r}")
        return loads_trace(row["payload"])

    def list_traces(self, filters: ListFilter | None = None) -> list[TraceSummary]:
        try:
            with self._connection() as connection:
                migrate(connection)
                rows = connection.execute(
                    """
                    SELECT id, name, status, started_at, ended_at, schema_version
                    FROM traces
                    ORDER BY started_at DESC
                    """
                ).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to list traces: {exc}") from exc
        summaries: list[TraceSummary] = []
        for row in rows:
            summary = TraceSummary(
                id=row["id"],
                name=row["name"],
                status=coerce_status(row["status"]),
                started_at=parse_datetime(row["started_at"], field_name="started_at"),
                ended_at=(
                    None
                    if row["ended_at"] is None
                    else parse_datetime(row["ended_at"], field_name="ended_at")
                ),
                schema_version=int(row["schema_version"]),
            )
            if _matches(summary, filters):
                summaries.append(summary)
        if filters and filters.limit is not None:
            return summaries[: max(0, filters.limit)]
        return summaries

    def delete_trace(self, trace_id: str) -> None:
        try:
            with self._connection() as connection:
                migrate(connection)
                cursor = connection.execute(
                    "DELETE FROM traces WHERE id = ?", (trace_id,)
                )
                if cursor.rowcount == 0:
                    raise StorageError(f"Trace not found: {trace_id!r}")
        except StorageError:
            raise
        except sqlite3.Error as exc:
            raise StorageError(f"Failed to delete trace: {exc}") from exc
