"""Unit tests for trace inspection helpers (AR-070)."""

from __future__ import annotations

from agentreplay.core.recorder import Recorder
from agentreplay.core.types import Status
from agentreplay.debugging import error_spans, span_path, span_tree, summarize_trace


def test_span_tree_and_errors() -> None:
    recorder = Recorder()
    with recorder.trace("t2") as trace:
        with recorder.span("root"):
            with recorder.span("child"):
                pass
        with recorder.span("boom") as boom:
            boom.record_error("fail", type="RuntimeError")
            boom.end(status=Status.ERROR)

    tree = span_tree(trace)
    assert [node.name for node in tree] == ["root", "boom"]
    assert [child.name for child in tree[0].children] == ["child"]
    errs = error_spans(trace)
    assert [span.name for span in errs] == ["boom"]
    assert span_path(trace, errs[0].id) == ["boom"]
    summary = summarize_trace(trace)
    assert summary.error_span_count == 1
    assert "request" not in summary.to_dict()
