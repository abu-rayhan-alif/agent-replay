"""Evaluator protocol (AR-081)."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agentreplay.core.trace import Trace
from agentreplay.evaluation.models import EvaluationResult

__all__ = ["Evaluator"]


@runtime_checkable
class Evaluator(Protocol):
    """Pluggable evaluator: ``evaluate(trace) -> EvaluationResult``."""

    @property
    def name(self) -> str:
        """Stable evaluator name for reports and registries."""

    def evaluate(self, trace: Trace) -> EvaluationResult:
        """Run the evaluator against ``trace`` (must be deterministic, offline)."""
