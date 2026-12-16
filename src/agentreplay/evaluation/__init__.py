"""Evaluation framework: models, runner, built-ins, registry, export."""

from __future__ import annotations

from agentreplay.evaluation.builtins import (
    AttributeEquals,
    InteractionCount,
    MaxLatency,
    SpanExists,
    TraceSucceeded,
)
from agentreplay.evaluation.export import export_report_json, report_to_json
from agentreplay.evaluation.models import (
    AssertionOutcome,
    EvaluationReport,
    EvaluationResult,
    Score,
)
from agentreplay.evaluation.protocol import Evaluator
from agentreplay.evaluation.registry import (
    clear_registry,
    get_evaluator,
    list_evaluators,
    register_evaluator,
    unregister_evaluator,
)
from agentreplay.evaluation.runner import run_evaluators

__all__ = [
    "AssertionOutcome",
    "AttributeEquals",
    "EvaluationReport",
    "EvaluationResult",
    "Evaluator",
    "InteractionCount",
    "MaxLatency",
    "Score",
    "SpanExists",
    "TraceSucceeded",
    "clear_registry",
    "export_report_json",
    "get_evaluator",
    "list_evaluators",
    "register_evaluator",
    "report_to_json",
    "run_evaluators",
    "unregister_evaluator",
]
