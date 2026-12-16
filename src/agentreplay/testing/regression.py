"""Regression suite runner: offline replay + evaluation against fixtures (AR-093)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentreplay.core.trace import Trace
from agentreplay.debugging import diff_traces
from agentreplay.evaluation import (
    EvaluationReport,
    Evaluator,
    TraceSucceeded,
    run_evaluators,
)
from agentreplay.exceptions import EvaluationError, StorageError
from agentreplay.replay import ReplayResult, ReplaySession
from agentreplay.testing.fixtures import load_trace_fixture

__all__ = [
    "RegressionCaseResult",
    "RegressionSuiteResult",
    "compare_to_baseline",
    "run_regression_case",
    "run_regression_suite",
]


@dataclass(slots=True)
class RegressionCaseResult:
    """Outcome for one golden fixture."""

    name: str
    passed: bool
    errors: list[str] = field(default_factory=list)
    diff_identical: bool | None = None
    evaluation: EvaluationReport | None = None
    replay: ReplayResult | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "errors": list(self.errors),
            "diff_identical": self.diff_identical,
            "evaluation": None
            if self.evaluation is None
            else self.evaluation.to_dict(),
            "replay": None if self.replay is None else self.replay.to_dict(),
        }


@dataclass(slots=True)
class RegressionSuiteResult:
    """Aggregate regression suite outcome (CI-friendly)."""

    cases: list[RegressionCaseResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.cases) and all(case.passed for case in self.cases)

    @property
    def failed(self) -> list[RegressionCaseResult]:
        return [case for case in self.cases if not case.passed]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "case_count": len(self.cases),
            "failed_count": len(self.failed),
            "cases": [case.to_dict() for case in self.cases],
        }


def compare_to_baseline(
    actual: Trace,
    baseline: Trace,
    *,
    evaluators: Sequence[Evaluator] | None = None,
    include_volatile: bool = False,
) -> RegressionCaseResult:
    """Compare ``actual`` to ``baseline`` using diff + optional evaluators."""
    errors: list[str] = []
    diff = diff_traces(baseline, actual, include_volatile=include_volatile)
    if not diff.identical:
        errors.append(
            "Structural diff failed: "
            + "; ".join(f"{change.path}[{change.kind}]" for change in diff.changes[:10])
        )
    selected = list(evaluators) if evaluators is not None else [TraceSucceeded()]
    evaluation = run_evaluators(actual, selected)
    if not evaluation.passed:
        errors.extend(
            f"{item.evaluator_name}: {item.message}" for item in evaluation.failed
        )
    return RegressionCaseResult(
        name=baseline.name,
        passed=not errors,
        errors=errors,
        diff_identical=diff.identical,
        evaluation=evaluation,
    )


def run_regression_case(
    fixture_name: str,
    *,
    root: Path | str | None = None,
    actual: Trace | None = None,
    replay_probe: Callable[[ReplaySession], None] | None = None,
    evaluators: Sequence[Evaluator] | None = None,
    allow_live: bool = False,
) -> RegressionCaseResult:
    """Load a fixture and optionally probe replay + compare ``actual``.

    When ``allow_live`` is true, raises :class:`EvaluationError` — regression
    suites are offline-only.
    """
    if allow_live:
        raise EvaluationError(
            "Regression suites are offline-only; allow_live is not permitted."
        )
    errors: list[str] = []
    replay_result: ReplayResult | None = None
    try:
        baseline = load_trace_fixture(fixture_name, root=root)
    except StorageError as exc:
        return RegressionCaseResult(
            name=fixture_name,
            passed=False,
            errors=[str(exc)],
        )

    if replay_probe is not None:
        try:
            with ReplaySession.from_trace(baseline, allow_live=False) as session:
                replay_probe(session)
            replay_result = session.result
            if replay_result is not None and not replay_result.success:
                errors.extend(replay_result.errors or ["Replay failed"])
                errors.extend(f"missing:{key}" for key in replay_result.missing_keys)
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")

    evaluation: EvaluationReport | None = None
    diff_identical: bool | None = None
    if actual is not None:
        case = compare_to_baseline(actual, baseline, evaluators=evaluators)
        errors.extend(case.errors)
        evaluation = case.evaluation
        diff_identical = case.diff_identical
    elif evaluators is not None:
        evaluation = run_evaluators(baseline, list(evaluators))
        if not evaluation.passed:
            errors.extend(
                f"{item.evaluator_name}: {item.message}" for item in evaluation.failed
            )

    return RegressionCaseResult(
        name=fixture_name,
        passed=not errors,
        errors=errors,
        diff_identical=diff_identical,
        evaluation=evaluation,
        replay=replay_result,
    )


def run_regression_suite(
    path: Path | str,
    *,
    actual_by_name: dict[str, Trace] | None = None,
    evaluators: Sequence[Evaluator] | None = None,
    pattern: str = "*.json",
) -> RegressionSuiteResult:
    """Run offline regression over all ``*.json`` fixtures in ``path``.

    Fixture order is deterministic (sorted by filename). Missing fixtures or
    schema errors become failed cases. Does not perform live network calls.
    """
    root = Path(path).expanduser().resolve()
    if not root.is_dir():
        raise StorageError(f"Regression fixture directory not found: {root}")
    files = sorted(root.glob(pattern))
    if not files:
        raise StorageError(f"No fixtures matching {pattern!r} under {root}")

    cases: list[RegressionCaseResult] = []
    actuals = actual_by_name or {}
    for file_path in files:
        name = file_path.stem
        cases.append(
            run_regression_case(
                name,
                root=root,
                actual=actuals.get(name),
                evaluators=evaluators,
                allow_live=False,
            )
        )
    return RegressionSuiteResult(cases=cases)
