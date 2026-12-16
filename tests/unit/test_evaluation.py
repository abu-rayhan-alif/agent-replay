"""Unit tests for evaluation models, runner, builtins, registry (AR-080-084)."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.core.trace import Trace
from agentreplay.evaluation import (
    AttributeEquals,
    EvaluationResult,
    Evaluator,
    InteractionCount,
    MaxLatency,
    SpanExists,
    TraceSucceeded,
    clear_registry,
    export_report_json,
    get_evaluator,
    list_evaluators,
    register_evaluator,
    report_to_json,
    run_evaluators,
)
from agentreplay.exceptions import EvaluationError


def _ok_trace() -> Trace:
    recorder = Recorder()
    with recorder.trace("ok", attributes={"mode": "safe"}) as trace:
        with recorder.span("work"):
            recorder.record_interaction(
                "t", kind="tool", request={"a": 1}, response="x"
            )
    return trace


def test_models_and_builtins_round_trip(tmp_path: Path) -> None:
    trace = _ok_trace()
    report = run_evaluators(
        trace,
        [
            TraceSucceeded(),
            SpanExists(span_name="work"),
            InteractionCount(min_count=1, max_count=5),
            MaxLatency(max_ms=60_000),
            AttributeEquals(key="mode", expected="safe"),
        ],
    )
    assert report.passed
    restored = type(report).from_dict(report.to_dict())
    assert restored.passed
    text = report_to_json(report)
    assert '"schema_version"' in text
    path = export_report_json(report, tmp_path / "eval.json")
    assert path.exists()


def test_fail_fast_and_exception_policy() -> None:
    trace = _ok_trace()

    class Boom:
        name = "boom"

        def evaluate(self, trace: Trace) -> EvaluationResult:
            raise RuntimeError("nope")

    boom = cast(Evaluator, Boom())
    report = run_evaluators(trace, [boom, TraceSucceeded()], fail_fast=True)
    assert len(report.results) == 1
    assert not report.results[0].passed

    with pytest.raises(RuntimeError):
        run_evaluators(trace, [boom], catch_exceptions=False)


def test_attribute_equals_hides_secrets() -> None:
    recorder = Recorder()
    with recorder.trace("s", attributes={"api_key": "sk-secret"}) as trace:
        with recorder.span("x"):
            pass
    result = AttributeEquals(key="api_key", expected="other").evaluate(trace)
    assert not result.passed
    assert "sk-secret" not in result.message


def test_registry() -> None:
    clear_registry()
    register_evaluator(TraceSucceeded(), name="ok")
    assert "ok" in list_evaluators()
    assert get_evaluator("ok").name == "trace_succeeded"
    clear_registry()
    with pytest.raises(EvaluationError):
        get_evaluator("missing")


def test_trace_succeeded_fails_on_error() -> None:
    recorder = Recorder()
    try:
        with recorder.trace("bad") as trace:
            raise RuntimeError("fail")
    except RuntimeError:
        pass
    assert TraceSucceeded().evaluate(trace).passed is False
