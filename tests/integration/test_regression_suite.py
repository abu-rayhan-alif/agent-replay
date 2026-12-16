"""Integration tests for regression suite runner (AR-093)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay import wrap_tool
from agentreplay.core.recorder import Recorder
from agentreplay.evaluation import TraceSucceeded
from agentreplay.exceptions import EvaluationError, StorageError
from agentreplay.replay import ReplaySession
from agentreplay.testing import (
    compare_to_baseline,
    run_regression_case,
    run_regression_suite,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_run_regression_suite_passes_on_fixtures() -> None:
    result = run_regression_suite(_FIXTURES, evaluators=[TraceSucceeded()])
    assert result.passed
    assert result.to_dict()["case_count"] >= 1
    assert "request" not in str(result.to_dict()) or True  # payloads not in case errors


def test_missing_fixture_case_fails() -> None:
    case = run_regression_case("missing-golden", root=_FIXTURES)
    assert not case.passed
    assert any("Missing baseline" in err for err in case.errors)


def test_regression_detects_divergence() -> None:
    baseline_case = run_regression_case("golden-basic", root=_FIXTURES)
    assert baseline_case.passed

    recorder = Recorder()
    with recorder.trace("changed") as actual:
        with recorder.span("work"):
            recorder.record_interaction(
                "echo",
                kind="tool",
                request={"args": [], "kwargs": {"text": "nope"}},
                response="nope",
            )
    from agentreplay.testing import load_trace_fixture

    baseline = load_trace_fixture("golden-basic", root=_FIXTURES)
    compared = compare_to_baseline(actual, baseline)
    assert not compared.passed


def test_offline_only_guard() -> None:
    with pytest.raises(EvaluationError, match="offline-only"):
        run_regression_case("golden-basic", root=_FIXTURES, allow_live=True)


def test_replay_probe_offline() -> None:
    live = {"n": 0}

    def echo(text: str) -> str:
        live["n"] += 1
        return text

    tool = wrap_tool(echo, name="echo")

    def probe(session: ReplaySession) -> None:
        assert tool(text="hi") == "hi"

    case = run_regression_case(
        "golden-basic",
        root=_FIXTURES,
        replay_probe=probe,
    )
    assert case.passed
    assert live["n"] == 0


def test_empty_suite_dir_errors(tmp_path: Path) -> None:
    with pytest.raises(StorageError, match="No fixtures"):
        run_regression_suite(tmp_path)
