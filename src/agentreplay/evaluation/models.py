"""Evaluation result models (AR-080)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from agentreplay.core.schema import SCHEMA_VERSION
from agentreplay.exceptions import EvaluationError

__all__ = [
    "AssertionOutcome",
    "EvaluationReport",
    "EvaluationResult",
    "Score",
]


@dataclass(slots=True)
class Score:
    """Optional numeric score for an evaluation."""

    value: float
    max_value: float | None = None
    unit: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.value,
            "max_value": self.max_value,
            "unit": self.unit,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Score:
        return cls(
            value=float(data["value"]),
            max_value=(
                None if data.get("max_value") is None else float(data["max_value"])
            ),
            unit=None if data.get("unit") is None else str(data["unit"]),
        )


@dataclass(slots=True)
class AssertionOutcome:
    """Pass/fail assertion detail within an evaluation."""

    name: str
    passed: bool
    message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "message": self.message,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AssertionOutcome:
        metadata = data.get("metadata", {})
        if not isinstance(metadata, Mapping):
            raise EvaluationError("AssertionOutcome.metadata must be a mapping.")
        return cls(
            name=str(data["name"]),
            passed=bool(data["passed"]),
            message=str(data.get("message", "")),
            metadata=dict(metadata),
        )


@dataclass(slots=True)
class EvaluationResult:
    """Outcome of a single evaluator run."""

    evaluator_name: str
    passed: bool
    message: str = ""
    score: Score | None = None
    assertions: list[AssertionOutcome] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "evaluator_name": self.evaluator_name,
            "passed": self.passed,
            "message": self.message,
            "score": None if self.score is None else self.score.to_dict(),
            "assertions": [item.to_dict() for item in self.assertions],
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EvaluationResult:
        metadata = data.get("metadata", {})
        if not isinstance(metadata, Mapping):
            raise EvaluationError("EvaluationResult.metadata must be a mapping.")
        assertions_raw = data.get("assertions", [])
        if not isinstance(assertions_raw, Sequence) or isinstance(
            assertions_raw, str | bytes
        ):
            raise EvaluationError("assertions must be a sequence.")
        score_raw = data.get("score")
        return cls(
            evaluator_name=str(data["evaluator_name"]),
            passed=bool(data["passed"]),
            message=str(data.get("message", "")),
            score=None if score_raw is None else Score.from_dict(score_raw),
            assertions=[AssertionOutcome.from_dict(item) for item in assertions_raw],
            metadata=dict(metadata),
        )


@dataclass(slots=True)
class EvaluationReport:
    """Aggregate report from running multiple evaluators."""

    results: list[EvaluationResult] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION
    trace_id: str | None = None

    @property
    def passed(self) -> bool:
        return all(item.passed for item in self.results)

    @property
    def failed(self) -> list[EvaluationResult]:
        return [item for item in self.results if not item.passed]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "trace_id": self.trace_id,
            "passed": self.passed,
            "results": [item.to_dict() for item in self.results],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EvaluationReport:
        results_raw = data.get("results", [])
        if not isinstance(results_raw, Sequence) or isinstance(
            results_raw, str | bytes
        ):
            raise EvaluationError("results must be a sequence.")
        return cls(
            results=[EvaluationResult.from_dict(item) for item in results_raw],
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            trace_id=(None if data.get("trace_id") is None else str(data["trace_id"])),
        )
