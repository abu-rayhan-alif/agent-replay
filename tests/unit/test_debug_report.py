"""Unit tests for debug_report (AR-073)."""

from __future__ import annotations

from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.debugging import debug_report
from agentreplay.replay import ReplayResult


def test_debug_report_includes_error_path() -> None:
    recorder = Recorder()
    with recorder.trace("fail") as trace:
        with recorder.span("parent"):
            with recorder.span("child") as span:
                span.record_error("boom", type="ValueError")
                span.end(status=Status.ERROR)
    report = debug_report(trace=trace)
    assert not report.success
    assert report.error_paths
    assert report.error_paths[0] == ["parent", "child"]
    assert any("boom" in msg for msg in report.error_messages)
    assert "request" not in report.to_dict()


def test_debug_report_from_replay_missing_keys() -> None:
    replay = ReplayResult(
        success=False,
        missing=1,
        missing_keys=["tool:x:abc"],
        errors=["No recorded interaction for match_key: 'tool:x:abc'"],
        trace_id="t1",
    )
    report = debug_report(replay=replay)
    assert not report.success
    assert report.missing_interaction_keys == ["tool:x:abc"]
    assert any("match_key" in step for step in report.suggested_next_steps)
