"""Built-in deterministic evaluators (AR-082). No network."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from agentreplay.core.trace import Trace
from agentreplay.core.types import Status
from agentreplay.debugging.inspect_helpers import find_spans_by_name
from agentreplay.evaluation.models import AssertionOutcome, EvaluationResult, Score

__all__ = [
    "AttributeEquals",
    "InteractionCount",
    "MaxLatency",
    "SpanExists",
    "TraceSucceeded",
]


@dataclass(slots=True)
class TraceSucceeded:
    """Pass when the trace status is OK."""

    name: str = "trace_succeeded"

    def evaluate(self, trace: Trace) -> EvaluationResult:
        passed = trace.status == Status.OK
        return EvaluationResult(
            evaluator_name=self.name,
            passed=passed,
            message=f"trace status is {trace.status}",
            assertions=[
                AssertionOutcome(
                    name="status_ok",
                    passed=passed,
                    message=f"expected ok, got {trace.status}",
                )
            ],
        )


@dataclass(slots=True)
class SpanExists:
    """Pass when at least one span with ``span_name`` exists."""

    span_name: str
    name: str = "span_exists"

    def evaluate(self, trace: Trace) -> EvaluationResult:
        found = find_spans_by_name(trace, self.span_name)
        passed = bool(found)
        return EvaluationResult(
            evaluator_name=self.name,
            passed=passed,
            message=(
                f"found {len(found)} span(s) named {self.span_name!r}"
                if passed
                else f"no span named {self.span_name!r}"
            ),
            metadata={"span_name": self.span_name, "count": len(found)},
        )


@dataclass(slots=True)
class MaxLatency:
    """Pass when total trace duration is at or under ``max_ms``."""

    max_ms: float
    name: str = "max_latency"

    def evaluate(self, trace: Trace) -> EvaluationResult:
        if trace.ended_at is None:
            return EvaluationResult(
                evaluator_name=self.name,
                passed=False,
                message="trace has no ended_at; cannot measure latency",
            )
        duration = trace.ended_at - trace.started_at
        if not isinstance(duration, timedelta):
            duration = timedelta(0)
        elapsed_ms = duration.total_seconds() * 1000.0
        passed = elapsed_ms <= self.max_ms
        return EvaluationResult(
            evaluator_name=self.name,
            passed=passed,
            message=f"latency {elapsed_ms:.2f}ms (max {self.max_ms}ms)",
            score=Score(value=elapsed_ms, max_value=self.max_ms, unit="ms"),
            metadata={"elapsed_ms": elapsed_ms, "max_ms": self.max_ms},
        )


@dataclass(slots=True)
class InteractionCount:
    """Pass when interaction count is within optional bounds."""

    min_count: int | None = None
    max_count: int | None = None
    name: str = "interaction_count"

    def evaluate(self, trace: Trace) -> EvaluationResult:
        count = len(trace.interactions)
        assertions: list[AssertionOutcome] = []
        passed = True
        if self.min_count is not None:
            ok = count >= self.min_count
            passed = passed and ok
            assertions.append(
                AssertionOutcome(
                    name="min_count",
                    passed=ok,
                    message=f"count={count} min={self.min_count}",
                )
            )
        if self.max_count is not None:
            ok = count <= self.max_count
            passed = passed and ok
            assertions.append(
                AssertionOutcome(
                    name="max_count",
                    passed=ok,
                    message=f"count={count} max={self.max_count}",
                )
            )
        if self.min_count is None and self.max_count is None:
            assertions.append(
                AssertionOutcome(
                    name="any",
                    passed=True,
                    message=f"count={count}",
                )
            )
        return EvaluationResult(
            evaluator_name=self.name,
            passed=passed,
            message=f"interaction_count={count}",
            score=Score(value=float(count)),
            assertions=assertions,
            metadata={"count": count},
        )


@dataclass(slots=True)
class AttributeEquals:
    """Pass when a trace or named span attribute equals ``expected``.

    Sensitive values are not echoed in the message when the attribute name
    looks secret-like; only pass/fail is reported.
    """

    key: str
    expected: Any
    span_name: str | None = None
    name: str = "attribute_equals"

    def evaluate(self, trace: Trace) -> EvaluationResult:
        actual: Any
        if self.span_name is None:
            actual = trace.attributes.get(self.key)
            source = "trace"
        else:
            spans = find_spans_by_name(trace, self.span_name)
            if not spans:
                return EvaluationResult(
                    evaluator_name=self.name,
                    passed=False,
                    message=f"span {self.span_name!r} not found",
                    metadata={"span_name": self.span_name, "key": self.key},
                )
            actual = spans[0].attributes.get(self.key)
            source = f"span:{self.span_name}"
        passed = actual == self.expected
        sensitive = _looks_sensitive(self.key)
        message = (
            f"{source}.{self.key} match={passed}"
            if sensitive
            else f"{source}.{self.key}={actual!r} expected={self.expected!r}"
        )
        return EvaluationResult(
            evaluator_name=self.name,
            passed=passed,
            message=message,
            metadata={"key": self.key, "source": source, "sensitive": sensitive},
        )


def _looks_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(
        token in lowered
        for token in ("password", "secret", "token", "api_key", "authorization")
    )
