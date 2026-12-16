"""Debugging, inspection, matching, and diff helpers."""

from __future__ import annotations

from agentreplay.debugging.diff import (
    DEFAULT_VOLATILE_FIELDS,
    DiffChange,
    DiffReport,
    diff_traces,
)
from agentreplay.debugging.inspect_helpers import (
    SpanNode,
    TraceSummary,
    error_spans,
    find_spans_by_name,
    span_path,
    span_tree,
    summarize_trace,
)
from agentreplay.debugging.match import (
    ExecutionMatchReport,
    MatchedPair,
    match_executions,
)
from agentreplay.debugging.report import DebugReport, debug_report

__all__ = [
    "DEFAULT_VOLATILE_FIELDS",
    "DebugReport",
    "DiffChange",
    "DiffReport",
    "ExecutionMatchReport",
    "MatchedPair",
    "SpanNode",
    "TraceSummary",
    "debug_report",
    "diff_traces",
    "error_spans",
    "find_spans_by_name",
    "match_executions",
    "span_path",
    "span_tree",
    "summarize_trace",
]
