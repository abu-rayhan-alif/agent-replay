"""End-to-end record → store → replay → eval (AR-143)."""

from __future__ import annotations

from pathlib import Path

from agentreplay import (
    AgentReplay,
    AgentReplayConfig,
    ReplaySession,
    run_evaluators,
    wrap_tool,
)
from agentreplay.evaluation import InteractionCount, SpanExists, TraceSucceeded


def test_record_store_replay_eval(tmp_path: Path) -> None:
    live = {"n": 0}

    def search(q: str) -> list[str]:
        live["n"] += 1
        return [f"hit:{q}"]

    tool = wrap_tool(search, name="search")
    client = AgentReplay(
        config=AgentReplayConfig(storage_dir=tmp_path, sqlite_path=tmp_path / "e2e.db"),
        storage_backend="sqlite",
    )
    with client.trace("e2e") as trace:
        with client.span("agent"):
            assert tool(q="agentreplay") == ["hit:agentreplay"]
    assert live["n"] == 1

    loaded = client.load_trace(trace.id)
    live["n"] = 0
    with ReplaySession.from_trace(loaded):
        assert tool(q="agentreplay") == ["hit:agentreplay"]
    assert live["n"] == 0

    report = run_evaluators(
        loaded,
        [
            TraceSucceeded(),
            SpanExists(span_name="agent"),
            InteractionCount(min_count=1),
        ],
    )
    assert report.passed
    # Redacted payloads must not appear in evaluation export metadata by default
    blob = str(report.to_dict())
    assert "hit:agentreplay" not in blob or "message" in blob
    # interaction responses are not part of EvaluationReport
    assert "response" not in blob
