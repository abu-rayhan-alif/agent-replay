"""Integration tests for SQLite storage (AR-034, AR-035)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.storage.base import ListFilter
from agentreplay.storage.sqlite import SQLiteStorage


def test_sqlite_round_trip_and_filters(tmp_path: Path) -> None:
    db = tmp_path / "agentreplay.db"
    storage = SQLiteStorage(db)
    recorder = Recorder()
    with recorder.trace("ok-run") as ok_trace:
        with recorder.span("s"):
            pass
    storage.save_trace(ok_trace)

    recorder2 = Recorder()
    with recorder2.trace("err-run") as err_trace:
        err_trace.mark_error()
    # force finalize with error
    if not err_trace.finalized:
        recorder2.end_trace(status=Status.ERROR)
    storage.save_trace(err_trace)

    loaded = storage.load_trace(ok_trace.id)
    assert loaded.name == "ok-run"
    errors = storage.list_traces(ListFilter(status=Status.ERROR))
    assert [item.name for item in errors] == ["err-run"]
    limited = storage.list_traces(ListFilter(limit=1))
    assert len(limited) == 1

    after = ok_trace.started_at - timedelta(seconds=1)
    before = ok_trace.started_at + timedelta(hours=1)
    timed = storage.list_traces(
        ListFilter(started_after=after, started_before=before, name_prefix="ok")
    )
    assert [item.name for item in timed] == ["ok-run"]
