"""Pytest plugin fixture smoke tests (AR-092)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import StorageError
from agentreplay.testing import assert_status_ok, load_trace_fixture


@pytest.mark.agentreplay
def test_plugin_config_and_storage_fixtures(
    agentreplay_config,
    agentreplay_storage,
) -> None:
    assert agentreplay_config.redaction_enabled is True
    assert agentreplay_config.allow_live_replay is False
    assert agentreplay_storage.list_traces() == []


@pytest.mark.agentreplay
def test_load_fixture_helper(
    load_agentreplay_fixture, agentreplay_fixture_root: Path
) -> None:
    # Prefer shipped fixtures when present under tests/fixtures
    shipped = Path(__file__).resolve().parents[1] / "fixtures"
    if shipped == agentreplay_fixture_root or (shipped / "golden-basic.json").exists():
        trace = load_trace_fixture("golden-basic", root=shipped)
        assert_status_ok(trace)
        loaded = (
            load_agentreplay_fixture("golden-basic")
            if agentreplay_fixture_root == shipped
            else trace
        )
        assert loaded.name == "golden-basic"


@pytest.mark.agentreplay
def test_save_fixture_requires_flag(
    save_agentreplay_fixture,
    agentreplay_update_goldens: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    with recorder.trace("tmp-golden") as trace:
        with recorder.span("s"):
            pass
    if not agentreplay_update_goldens:
        with pytest.raises(StorageError, match="update=True"):
            save_agentreplay_fixture("blocked", trace)
