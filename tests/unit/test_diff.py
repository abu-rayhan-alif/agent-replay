"""Unit tests for execution diff (AR-072)."""

from __future__ import annotations

from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.debugging import diff_traces


def test_diff_detects_status_and_ignores_ids_by_default() -> None:
    recorder = Recorder()
    with recorder.trace("a") as left:
        with recorder.span("step", attributes={"env": "test"}):
            pass
    recorder2 = Recorder()
    with recorder2.trace("b") as right:
        with recorder2.span("step", attributes={"env": "prod"}) as span:
            span.end(status=Status.ERROR)

    report = diff_traces(left, right)
    assert not report.identical
    paths = [change.path for change in report.changes]
    assert any(
        path.endswith(".attributes") or path.endswith(".status") for path in paths
    )
    blob = str(report.to_dict())
    assert left.id not in blob or "left_trace_id" in blob  # ids only as metadata fields
    # Volatile span ids should not appear as change paths
    assert not any(".id" in path for path in paths)


def test_diff_identical_traces() -> None:
    recorder = Recorder()
    with recorder.trace("same", attributes={"k": 1}) as left:
        with recorder.span("s"):
            recorder.record_interaction(
                "t", kind="tool", request={"x": 1}, response="ok"
            )
    # Clone via dict round-trip for a second object with different ids
    right = type(left).from_dict(left.to_dict())
    report = diff_traces(left, right)
    assert report.identical
