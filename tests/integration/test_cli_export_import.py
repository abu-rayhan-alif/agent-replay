"""Integration tests for CLI export/import round-trip (AR-055)."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from agentreplay.cli.main import app
from agentreplay.core.recorder import Recorder
from agentreplay.storage.sqlite import SQLiteStorage

runner = CliRunner()


def _seed_db(db: Path) -> str:
    recorder = Recorder()
    with recorder.trace("export-demo") as trace:
        with recorder.span("work"):
            recorder.record_interaction(
                "echo",
                kind="tool",
                request={"args": [], "kwargs": {"text": "hi"}},
                response="hi",
                attributes={"api_key": "sk-abcdefghijklmnop"},
            )
    storage = SQLiteStorage(db)
    storage.save_trace(trace)
    return trace.id


def test_export_import_round_trip(tmp_path: Path) -> None:
    db = tmp_path / "a.db"
    out = tmp_path / "trace.json"
    trace_id = _seed_db(db)

    export = runner.invoke(
        app,
        ["export", trace_id, "--db", str(db), "-o", str(out)],
    )
    assert export.exit_code == 0, export.stdout + export.stderr
    assert out.is_file()
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["id"] == trace_id
    # Redaction default should mask secrets
    dumped = json.dumps(payload)
    assert "sk-abcdefghijklmnop" not in dumped

    db2 = tmp_path / "b.db"
    imported = runner.invoke(
        app,
        ["import", str(out), "--db", str(db2)],
    )
    assert imported.exit_code == 0, imported.stdout + imported.stderr

    storage = SQLiteStorage(db2)
    loaded = storage.load_trace(trace_id)
    assert loaded.name == "export-demo"
    assert len(loaded.interactions) == 1


def test_export_refuses_overwrite_without_force(tmp_path: Path) -> None:
    db = tmp_path / "a.db"
    out = tmp_path / "trace.json"
    out.write_text("{}", encoding="utf-8")
    trace_id = _seed_db(db)
    result = runner.invoke(
        app,
        ["export", trace_id, "--db", str(db), "-o", str(out)],
    )
    assert result.exit_code == 1
    assert "Refusing to overwrite" in result.stdout + result.stderr


def test_import_refuses_existing_without_force(tmp_path: Path) -> None:
    db = tmp_path / "a.db"
    out = tmp_path / "trace.json"
    trace_id = _seed_db(db)
    runner.invoke(app, ["export", trace_id, "--db", str(db), "-o", str(out), "--force"])
    again = runner.invoke(app, ["import", str(out), "--db", str(db)])
    assert again.exit_code == 1
    assert "already exists" in again.stdout + again.stderr


def test_import_invalid_schema(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"schema_version": 999, "id": "x", "name": "n"}', encoding="utf-8")
    db = tmp_path / "a.db"
    result = runner.invoke(app, ["import", str(bad), "--db", str(db)])
    assert result.exit_code == 1
    assert (
        "Invalid" in result.stdout + result.stderr
        or "schema" in (result.stdout + result.stderr).lower()
    )


def test_import_refuses_pickle_bytes(tmp_path: Path) -> None:
    pickle_file = tmp_path / "evil.pkl"
    pickle_file.write_bytes(b"\x80\x04\x95")
    db = tmp_path / "a.db"
    result = runner.invoke(app, ["import", str(pickle_file), "--db", str(db)])
    assert result.exit_code == 1
    assert "pickle" in (result.stdout + result.stderr).lower()


def test_import_force_overwrite(tmp_path: Path) -> None:
    db = tmp_path / "a.db"
    out = tmp_path / "trace.json"
    trace_id = _seed_db(db)
    export = runner.invoke(
        app, ["export", trace_id, "--db", str(db), "-o", str(out), "--no-redact"]
    )
    assert export.exit_code == 0, export.stdout + export.stderr
    # Mutate name in file then force import
    payload = json.loads(out.read_text(encoding="utf-8"))
    payload["name"] = "renamed"
    out.write_text(json.dumps(payload), encoding="utf-8")
    forced = runner.invoke(
        app, ["import", str(out), "--db", str(db), "--force", "--no-redact"]
    )
    assert forced.exit_code == 0, forced.stdout + forced.stderr
    loaded = SQLiteStorage(db).load_trace(trace_id)
    assert loaded.name == "renamed"


def test_export_missing_trace(tmp_path: Path) -> None:
    db = tmp_path / "empty.db"
    SQLiteStorage(db)  # create empty db
    result = runner.invoke(
        app,
        ["export", "missing-id", "--db", str(db), "-o", str(tmp_path / "x.json")],
    )
    assert result.exit_code == 1
