"""Tests for SQLite migrations (AR-033)."""

from __future__ import annotations

import sqlite3

from agentreplay.storage.sqlite_schema import migrate


def test_migrate_idempotent(tmp_path: object) -> None:
    from pathlib import Path

    db = Path(tmp_path) / "t.db"  # type: ignore[arg-type]
    connection = sqlite3.connect(db)
    try:
        v1 = migrate(connection)
        v2 = migrate(connection)
        assert v1 == 1
        assert v2 == 1
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        assert {"schema_meta", "traces", "spans", "interactions"} <= tables
    finally:
        connection.close()
