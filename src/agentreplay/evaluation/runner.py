"""Evaluator runner / aggregator (AR-081)."""

from __future__ import annotations

from collections.abc import Sequence

from agentreplay.core.trace import Trace
from agentreplay.evaluation.models import EvaluationReport, EvaluationResult
from agentreplay.evaluation.protocol import Evaluator
from agentreplay.exceptions import EvaluationError
from agentreplay.logging_utils import get_logger

__all__ = ["run_evaluators"]

_logger = get_logger("evaluation.runner")


def run_evaluators(
    trace: Trace,
    evaluators: Sequence[Evaluator],
    *,
    fail_fast: bool = False,
    catch_exceptions: bool = True,
) -> EvaluationReport:
    """Execute evaluators against ``trace`` and return an aggregate report.

    When ``catch_exceptions`` is true (default), evaluator exceptions become
    failed :class:`EvaluationResult` entries. When false, exceptions propagate.
    ``fail_fast`` stops after the first failing result.
    """
    if not evaluators:
        raise EvaluationError("run_evaluators requires at least one evaluator.")

    results: list[EvaluationResult] = []
    for evaluator in evaluators:
        name = getattr(evaluator, "name", type(evaluator).__name__)
        try:
            result = evaluator.evaluate(trace)
        except Exception as exc:
            if not catch_exceptions:
                raise
            _logger.debug("evaluator %s raised: %s", name, exc)
            result = EvaluationResult(
                evaluator_name=str(name),
                passed=False,
                message=f"{type(exc).__name__}: {exc}",
                metadata={"exception_type": type(exc).__name__},
            )
        if not isinstance(result, EvaluationResult):
            raise EvaluationError(
                f"Evaluator {name!r} returned {type(result).__name__}, "
                "expected EvaluationResult."
            )
        results.append(result)
        if fail_fast and not result.passed:
            break
    return EvaluationReport(results=results, trace_id=trace.id)
