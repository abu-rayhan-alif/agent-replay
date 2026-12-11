"""Failure debug report generator (AR-073)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agentreplay.core.trace import Trace
from agentreplay.core.types import Status
from agentreplay.debugging.inspect_helpers import (
    error_spans,
    span_path,
    summarize_trace,
)
from agentreplay.replay.result import ReplayResult

__all__ = ["DebugReport", "debug_report"]


@dataclass(slots=True)
class DebugReport:
    """Concise failure triage report without sensitive payloads."""

    success: bool
    title: str
    trace_id: str | None = None
    status: str | None = None
    error_paths: list[list[str]] = field(default_factory=list)
    error_messages: list[str] = field(default_factory=list)
    missing_interaction_keys: list[str] = field(default_factory=list)
    unused_interaction_keys: list[str] = field(default_factory=list)
    suggested_next_steps: list[str] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "title": self.title,
            "trace_id": self.trace_id,
            "status": self.status,
            "error_paths": [list(path) for path in self.error_paths],
            "error_messages": list(self.error_messages),
            "missing_interaction_keys": list(self.missing_interaction_keys),
            "unused_interaction_keys": list(self.unused_interaction_keys),
            "suggested_next_steps": list(self.suggested_next_steps),
            "summary": dict(self.summary),
        }


def debug_report(
    *,
    trace: Trace | None = None,
    replay: ReplayResult | None = None,
) -> DebugReport:
    """Build a failure-oriented report from a Trace and/or ReplayResult."""
    if trace is None and replay is None:
        raise ValueError("debug_report requires trace and/or replay")

    suggestions: list[str] = []
    error_paths: list[list[str]] = []
    error_messages: list[str] = []
    summary: dict[str, Any] = {}
    trace_id: str | None = None
    status: str | None = None
    success = True
    title = "OK"

    if trace is not None:
        trace_id = trace.id
        status = str(trace.status)
        summary = summarize_trace(trace).to_dict()
        if trace.status == Status.ERROR or error_spans(trace):
            success = False
            title = "Trace failure"
        for span in error_spans(trace):
            error_paths.append(span_path(trace, span.id))
            message = None
            if span.error is not None:
                message = getattr(span.error, "message", None) or str(span.error)
            if not message:
                message = str(span.attributes.get("error.message", "error"))
            error_messages.append(f"{span.name}: {message}")
            suggestions.append(
                f"Inspect span path {' > '.join(span_path(trace, span.id)) or span.name}"
            )

    missing: list[str] = []
    unused: list[str] = []
    if replay is not None:
        trace_id = trace_id or replay.trace_id
        missing = list(replay.missing_keys)
        unused = list(replay.unused_keys)
        if not replay.success or missing:
            success = False
            title = "Replay failure" if trace is None else title
        for err in replay.errors:
            error_messages.append(err)
        if missing:
            suggestions.append(
                "Record missing interactions or align match_key generation "
                "(name/kind/request)."
            )
        if unused:
            suggestions.append(
                "Review unused recorded interactions for outdated fixtures."
            )
        if replay.allow_live:
            suggestions.append(
                "allow_live was enabled — re-run offline to ensure reproducibility."
            )

    if success:
        title = "OK"
        suggestions.append("No failures detected.")
    elif not suggestions:
        suggestions.append("Inspect the trace with agentreplay inspect <id>.")

    # Deduplicate while preserving order.
    seen: set[str] = set()
    unique_steps: list[str] = []
    for step in suggestions:
        if step not in seen:
            seen.add(step)
            unique_steps.append(step)

    return DebugReport(
        success=success,
        title=title,
        trace_id=trace_id,
        status=status,
        error_paths=error_paths,
        error_messages=error_messages,
        missing_interaction_keys=missing,
        unused_interaction_keys=unused,
        suggested_next_steps=unique_steps,
        summary=summary,
    )
