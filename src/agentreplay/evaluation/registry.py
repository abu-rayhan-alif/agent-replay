"""Custom evaluator registration (AR-083)."""

from __future__ import annotations

from agentreplay.evaluation.protocol import Evaluator
from agentreplay.exceptions import EvaluationError

__all__ = [
    "clear_registry",
    "get_evaluator",
    "list_evaluators",
    "register_evaluator",
    "unregister_evaluator",
]

_REGISTRY: dict[str, Evaluator] = {}


def register_evaluator(evaluator: Evaluator, *, name: str | None = None) -> str:
    """Register ``evaluator`` under ``name`` (defaults to ``evaluator.name``)."""
    raw_name = name if name is not None else getattr(evaluator, "name", "")
    key = str(raw_name).strip()
    if not key:
        raise EvaluationError("Evaluator registration requires a non-empty name.")
    if not isinstance(evaluator, Evaluator) and not callable(
        getattr(evaluator, "evaluate", None)
    ):
        raise EvaluationError("Evaluator must provide evaluate(trace).")
    _REGISTRY[key] = evaluator
    return key


def unregister_evaluator(name: str) -> None:
    """Remove a registered evaluator by name."""
    _REGISTRY.pop(name, None)


def get_evaluator(name: str) -> Evaluator:
    """Return a registered evaluator or raise :class:`EvaluationError`."""
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        raise EvaluationError(f"Unknown evaluator: {name!r}") from exc


def list_evaluators() -> list[str]:
    """Return registered evaluator names (sorted)."""
    return sorted(_REGISTRY)


def clear_registry() -> None:
    """Clear all registered evaluators (tests)."""
    _REGISTRY.clear()
