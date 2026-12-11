"""Integration: record → persist → load → replay without live side effects."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay import AgentReplay, AgentReplayConfig, wrap_tool
from agentreplay.exceptions import ReplayError
from agentreplay.replay import ReplaySession


def test_record_persist_load_replay_wrapped_tool(tmp_path: Path) -> None:
    live_calls = {"n": 0}

    def weather(city: str) -> dict[str, str]:
        live_calls["n"] += 1
        return {"city": city, "temp": "20C"}

    tool = wrap_tool(weather, name="weather")
    config = AgentReplayConfig(
        storage_dir=tmp_path / "data",
        sqlite_path=tmp_path / "replay.db",
    )
    client = AgentReplay(config=config, storage_backend="sqlite")

    with client.trace("weather-run") as trace:
        assert tool(city="Dhaka") == {"city": "Dhaka", "temp": "20C"}
    assert live_calls["n"] == 1

    loaded = client.load_trace(trace.id)
    assert loaded.interactions

    # Replay: live function must not run.
    live_calls["n"] = 0
    with ReplaySession.from_storage(client.storage, trace.id) as session:
        assert tool(city="Dhaka") == {"city": "Dhaka", "temp": "20C"}
    result = session.result
    assert result is not None
    assert live_calls["n"] == 0
    assert result.success
    assert result.matched == 1
    assert "20C" not in result.errors


def test_missing_interaction_does_not_call_live(tmp_path: Path) -> None:
    live_calls = {"n": 0}

    def search(q: str) -> str:
        live_calls["n"] += 1
        return f"live:{q}"

    tool = wrap_tool(search, name="search")
    config = AgentReplayConfig(storage_dir=tmp_path, sqlite_path=tmp_path / "m.db")
    client = AgentReplay(config=config, storage_backend="memory")

    with client.trace("empty-ish") as trace:
        with client.span("s"):
            pass

    with ReplaySession.from_trace(trace):
        with pytest.raises(ReplayError, match="No recorded interaction"):
            tool(q="x")
    assert live_calls["n"] == 0


def test_fifo_duplicate_match_keys(tmp_path: Path) -> None:
    counter = {"n": 0}

    def tick() -> int:
        counter["n"] += 1
        return counter["n"]

    tool = wrap_tool(tick, name="tick")
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=tmp_path, sqlite_path=tmp_path / "d.db"),
        storage_backend="memory",
    )
    with client.trace("dup") as trace:
        assert tool() == 1
        assert tool() == 2

    counter["n"] = 0
    with ReplaySession.from_trace(trace):
        assert tool() == 1
        assert tool() == 2
    assert counter["n"] == 0
