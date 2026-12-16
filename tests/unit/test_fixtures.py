"""Unit tests for golden fixture workflow (AR-090, AR-094)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import StorageError
from agentreplay.testing import (
    load_trace_fixture,
    save_trace_fixture,
    scan_fixture_for_secrets,
)


def test_load_shipped_golden_basic() -> None:
    root = Path(__file__).resolve().parents[1] / "fixtures"
    trace = load_trace_fixture("golden-basic", root=root)
    assert trace.name == "golden-basic"
    assert trace.schema_version == 1
    assert len(trace.interactions) == 1


def test_missing_baseline_fails_clearly(tmp_path: Path) -> None:
    with pytest.raises(StorageError, match="Missing baseline"):
        load_trace_fixture("does-not-exist", root=tmp_path)


def test_incompatible_schema_fails(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text('{"schema_version": 999, "id": "x", "name": "n"}', encoding="utf-8")
    with pytest.raises(StorageError, match="Unsupported schema_version"):
        load_trace_fixture("bad", root=tmp_path)


def test_save_requires_explicit_update(tmp_path: Path) -> None:
    recorder = Recorder()
    with recorder.trace("t") as trace:
        with recorder.span("s"):
            pass
    with pytest.raises(StorageError, match="update=True"):
        save_trace_fixture("new", trace, root=tmp_path, update=False)
    path = save_trace_fixture("new", trace, root=tmp_path, update=True)
    assert path.is_file()


def test_secret_scan_blocks_write(tmp_path: Path) -> None:
    recorder = Recorder()
    with recorder.trace("secret") as trace:
        with recorder.span("s"):
            recorder.record_interaction(
                "x",
                kind="tool",
                request={"api_key": "sk-abcdefghijklmnopqr"},
                response="ok",
            )
    with pytest.raises(StorageError, match="secrets"):
        save_trace_fixture("secret", trace, root=tmp_path, update=True)
    assert scan_fixture_for_secrets('token = "sk-abcdefghijklmnopqr"')
