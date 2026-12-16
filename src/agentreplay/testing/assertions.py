"""Trace assertion helpers for regression tests (AR-091)."""

from __future__ import annotations

from collections.abc import Sequence

from agentreplay.core.interaction import InteractionRecord
from agentreplay.core.trace import Trace
from agentreplay.core.types import Status
from agentreplay.debugging import (
    diff_traces,
    error_spans,
    find_spans_by_name,
    match_executions,
)
from agentreplay.debugging.diff import DiffReport

__all__ = [
    "assert_interactions_match_fixture",
    "assert_no_error_spans",
    "assert_span_present",
    "assert_status_ok",
    "assert_traces_equivalent",
]


def assert_status_ok(trace: Trace) -> None:
    """Assert the trace status is OK."""
    if trace.status != Status.OK:
        raise AssertionError(
            f"Expected trace status ok, got {trace.status!s} "
            f"(trace_id={trace.id}, name={trace.name!r})"
        )


def assert_span_present(trace: Trace, name: str) -> None:
    """Assert at least one span named ``name`` exists."""
    found = find_spans_by_name(trace, name)
    if not found:
        names = [span.name for span in trace.spans if hasattr(span, "name")]
        raise AssertionError(f"Expected span named {name!r}. Available spans: {names}")


def assert_no_error_spans(trace: Trace) -> None:
    """Assert there are no error spans on the trace."""
    errors = error_spans(trace)
    if errors:
        detail = ", ".join(f"{span.name}[{span.id}]" for span in errors)
        raise AssertionError(f"Unexpected error spans: {detail}")


def assert_interactions_match_fixture(
    actual: Trace,
    baseline: Trace,
    *,
    require_full_match: bool = True,
) -> None:
    """Assert interaction match_keys align with a baseline fixture trace."""
    report = match_executions(baseline, actual)
    if require_full_match and not report.fully_matched:
        raise AssertionError(
            "Interaction sequences do not match fixture.\n"
            f"unmatched_baseline={report.unmatched_left}\n"
            f"unmatched_actual={report.unmatched_right}"
        )


def assert_traces_equivalent(
    actual: Trace,
    baseline: Trace,
    *,
    include_volatile: bool = False,
) -> DiffReport:
    """Assert structural equivalence using :func:`diff_traces`.

    Returns the (empty) DiffReport on success for optional inspection.
    """
    report = diff_traces(baseline, actual, include_volatile=include_volatile)
    if not report.identical:
        lines = [
            f"[{change.kind}] {change.path}: {change.left!r} -> {change.right!r}"
            for change in report.changes
        ]
        raise AssertionError(
            "Traces are not equivalent to baseline.\n" + "\n".join(lines)
        )
    return report


def interaction_keys(trace: Trace) -> list[str]:
    """Return ordered interaction match keys."""
    keys: list[str] = []
    for item in trace.interactions:
        if isinstance(item, InteractionRecord):
            keys.append(item.match_key)
    return keys


def assert_interaction_count(
    trace: Trace, *, expected: int | None = None, minimum: int | None = None
) -> None:
    """Assert interaction count equals ``expected`` and/or is at least ``minimum``."""
    count = len(trace.interactions)
    if expected is not None and count != expected:
        raise AssertionError(f"Expected {expected} interaction(s), found {count}")
    if minimum is not None and count < minimum:
        raise AssertionError(
            f"Expected at least {minimum} interaction(s), found {count}"
        )


def assert_all(trace: Trace, checks: Sequence[object]) -> None:
    """Run a sequence of callables ``check(trace)`` for composition."""
    for check in checks:
        if not callable(check):
            raise TypeError(f"Check must be callable, got {type(check).__name__}")
        check(trace)
