"""Pytest regression example using AgentReplay fixtures (AR-152)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay import wrap_tool
from agentreplay.core.recorder import Recorder
from agentreplay.replay import ReplaySession
from agentreplay.testing import (
    assert_interactions_match_fixture,
    assert_span_present,
    assert_status_ok,
    load_trace_fixture,
    run_regression_suite,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.mark.agentreplay
def test_offline_replay_against_golden() -> None:
    if not (FIXTURES / "demo-golden.json").exists():
        pytest.skip("Run examples/replay_regression/main.py once to create the golden")
    baseline = load_trace_fixture("demo-golden", root=FIXTURES)
    assert_status_ok(baseline)
    assert_span_present(baseline, "work")

    live = {"n": 0}

    def echo(text: str) -> str:
        live["n"] += 1
        return text.upper()

    tool = wrap_tool(echo, name="echo")
    with ReplaySession.from_trace(baseline):
        assert tool(text="hi") == "HI"
    assert live["n"] == 0


@pytest.mark.agentreplay
def test_current_run_matches_fixture_structure() -> None:
    if not (FIXTURES / "demo-golden.json").exists():
        pytest.skip("Run examples/replay_regression/main.py once to create the golden")
    baseline = load_trace_fixture("demo-golden", root=FIXTURES)

    def echo(text: str) -> str:
        return text.upper()

    tool = wrap_tool(echo, name="echo")
    recorder = Recorder()
    with recorder.trace("current") as actual:
        with recorder.span("work"):
            tool(text="hi")
    assert_interactions_match_fixture(actual, baseline)


@pytest.mark.agentreplay
def test_suite_runner_on_example_fixtures() -> None:
    if not FIXTURES.exists() or not any(FIXTURES.glob("*.json")):
        pytest.skip("No example fixtures yet")
    result = run_regression_suite(FIXTURES)
    assert result.passed, result.to_dict()
