"""SQLite schema and migrations (AR-033)."""

from __future__ import annotations

import sqlite3
from typing import Final

from agentreplay.exceptions import StorageError

SCHEMA_META_KEY: Final[str] = "schema_version"

MIGRATIONS: Final[dict[int, str]] = {
    1: """
    CREATE TABLE IF NOT EXISTS traces (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        status TEXT NOT NULL,
        started_at TEXT NOT NULL,
        ended_at TEXT,
        schema_version INTEGER NOT NULL,
        payload TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_traces_started_at ON traces(started_at DESC);
    CREATE INDEX IF NOT EXISTS idx_traces_status ON traces(status);
    CREATE INDEX IF NOT EXISTS idx_traces_name ON traces(name);
    CREATE TABLE IF NOT EXISTS spans (
        id TEXT PRIMARY KEY,
        trace_id TEXT NOT NULL,
        parent_span_id TEXT,
        name TEXT NOT NULL,
        kind TEXT NOT NULL,
        status TEXT NOT NULL,
        started_at TEXT NOT NULL,
        ended_at TEXT,
        FOREIGN KEY(trace_id) REFERENCES traces(id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_spans_trace_id ON spans(trace_id);
    CREATE TABLE IF NOT EXISTS interactions (
        id TEXT PRIMARY KEY,
        trace_id TEXT NOT NULL,
        span_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        name TEXT NOT NULL,
        match_key TEXT NOT NULL,
        recorded_at TEXT NOT NULL,
        FOREIGN KEY(trace_id) REFERENCES traces(id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_interactions_trace_id ON interactions(trace_id);
    CREATE INDEX IF NOT EXISTS idx_interactions_match_key ON interactions(match_key);
    """
}


def migrate(connection: sqlite3.Connection) -> int:
    """Apply migrations idempotently; return the active schema version."""
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )
    row = connection.execute(
        "SELECT value FROM schema_meta WHERE key = ?", (SCHEMA_META_KEY,)
    ).fetchone()
    current = int(row[0]) if row else 0
    for version in sorted(MIGRATIONS):
        if version <= current:
            continue
        try:
            connection.executescript(MIGRATIONS[version])
            connection.execute(
                "INSERT INTO schema_meta(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (SCHEMA_META_KEY, str(version)),
            )
            connection.commit()
            current = version
        except sqlite3.Error as exc:
            connection.rollback()
            raise StorageError(f"SQLite migration to v{version} failed: {exc}") from exc
    return current
