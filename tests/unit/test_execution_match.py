"""Unit tests for execution matching (AR-071)."""

from __future__ import annotations

from agentreplay.core.recorder import Recorder
from agentreplay.core.trace import Trace
from agentreplay.debugging import match_executions


def _trace_with_keys(*keys: str) -> Trace:
    recorder = Recorder()
    with recorder.trace("run") as trace:
        with recorder.span("s"):
            for key in keys:
                recorder.record_interaction(
                    "tool",
                    kind="tool",
                    request={"k": key},
                    response=key,
                    # force distinct keys via request
                )
    # overwrite match keys for deterministic tests
    for index, key in enumerate(keys):
        trace.interactions[index].match_key = key
    return trace


def test_identical_traces_fully_match() -> None:
    left = _trace_with_keys("a", "b")
    right = _trace_with_keys("a", "b")
    report = match_executions(left, right)
    assert report.fully_matched
    assert len(report.matched) == 2


def test_divergent_traces_report_unmatched() -> None:
    left = _trace_with_keys("a", "b")
    right = _trace_with_keys("a", "c")
    report = match_executions(left, right)
    assert not report.fully_matched
    assert report.unmatched_left[0]["match_key"] == "b"
    assert report.unmatched_right[0]["match_key"] == "c"
    assert "request" not in report.unmatched_left[0]
