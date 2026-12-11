"""Integration tests for filesystem storage (AR-032, AR-035)."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import StorageError
from agentreplay.storage.base import ListFilter
from agentreplay.storage.filesystem import FilesystemStorage


def test_filesystem_save_load_list_delete(tmp_path: Path) -> None:
    storage = FilesystemStorage(tmp_path)
    recorder = Recorder()
    with recorder.trace("fs-run") as trace:
        with recorder.span("step"):
            pass
    storage.save_trace(trace)
    loaded = storage.load_trace(trace.id)
    assert loaded.name == "fs-run"
    listed = storage.list_traces(
        ListFilter(
            name_prefix="fs",
            started_after=trace.started_at - timedelta(seconds=1),
            started_before=trace.started_at + timedelta(hours=1),
        )
    )
    assert [item.id for item in listed] == [trace.id]
    storage.delete_trace(trace.id)
    with pytest.raises(StorageError):
        storage.load_trace(trace.id)


def test_path_traversal_rejected(tmp_path: Path) -> None:
    storage = FilesystemStorage(tmp_path)
    with pytest.raises(StorageError):
        storage._path_for("../evil")
