"""Aggregate evaluation report export (AR-084)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agentreplay.evaluation.models import EvaluationReport
from agentreplay.exceptions import EvaluationError

__all__ = ["export_report_json", "report_to_json"]


def report_to_json(report: EvaluationReport, *, indent: int | None = 2) -> str:
    """Serialize an :class:`EvaluationReport` to a JSON string."""
    payload = report.to_dict()
    _validate_export_keys(payload)
    return json.dumps(payload, indent=indent, sort_keys=True, default=str)


def export_report_json(
    report: EvaluationReport,
    path: Path | str,
    *,
    indent: int | None = 2,
) -> Path:
    """Write ``report`` JSON to ``path`` and return the resolved path."""
    target = Path(path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report_to_json(report, indent=indent), encoding="utf-8")
    return target


def _validate_export_keys(payload: dict[str, Any]) -> None:
    required = {"schema_version", "passed", "results"}
    missing = required - set(payload)
    if missing:
        raise EvaluationError(f"Evaluation export missing keys: {sorted(missing)}")
