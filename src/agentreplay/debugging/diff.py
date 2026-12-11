"""Execution diff engine between two traces (AR-072)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from agentreplay.core.span import Span
from agentreplay.core.trace import Trace
from agentreplay.debugging.match import ExecutionMatchReport, match_executions

__all__ = [
    "DEFAULT_VOLATILE_FIELDS",
    "DiffChange",
    "DiffReport",
    "diff_traces",
]

DEFAULT_VOLATILE_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "trace_id",
        "span_id",
        "parent_span_id",
        "started_at",
        "ended_at",
        "recorded_at",
        "timestamp",
        "timestamps",
        "request_id",
        "nonce",
    }
)

# Attribute / payload keys that must never appear in diffs.
_SENSITIVE_KEYS: frozenset[str] = frozenset(
    {
        "request",
        "response",
        "input",
        "output",
        "prompt",
        "messages",
        "content",
        "authorization",
        "api_key",
        "password",
        "token",
        "secret",
    }
)


@dataclass(slots=True)
class DiffChange:
    """One structural difference (no sensitive payloads)."""

    path: str
    left: Any
    right: Any
    kind: str = "changed"  # added | removed | changed

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "left": self.left,
            "right": self.right,
            "kind": self.kind,
        }


@dataclass(slots=True)
class DiffReport:
    """Structured diff of two traces."""

    identical: bool
    changes: list[DiffChange] = field(default_factory=list)
    interaction_match: ExecutionMatchReport | None = None
    left_trace_id: str | None = None
    right_trace_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "identical": self.identical,
            "changes": [item.to_dict() for item in self.changes],
            "interaction_match": (
                None
                if self.interaction_match is None
                else self.interaction_match.to_dict()
            ),
            "left_trace_id": self.left_trace_id,
            "right_trace_id": self.right_trace_id,
        }


def diff_traces(
    left: Trace,
    right: Trace,
    *,
    include_volatile: bool = False,
    volatile_fields: Sequence[str] | None = None,
) -> DiffReport:
    """Compare two traces at status, span, and interaction levels."""
    volatile = set(DEFAULT_VOLATILE_FIELDS)
    if volatile_fields is not None:
        volatile = {item.strip() for item in volatile_fields if str(item).strip()}
    if include_volatile:
        volatile = set()

    changes: list[DiffChange] = []
    if left.name != right.name:
        changes.append(DiffChange(path="trace.name", left=left.name, right=right.name))
    if str(left.status) != str(right.status):
        changes.append(
            DiffChange(
                path="trace.status",
                left=str(left.status),
                right=str(right.status),
            )
        )

    left_spans = [s for s in left.spans if isinstance(s, Span)]
    right_spans = [s for s in right.spans if isinstance(s, Span)]
    span_count = max(len(left_spans), len(right_spans))
    for index in range(span_count):
        path = f"spans[{index}]"
        if index >= len(left_spans):
            changes.append(
                DiffChange(
                    path=path,
                    left=None,
                    right={
                        "name": right_spans[index].name,
                        "kind": str(right_spans[index].kind),
                    },
                    kind="added",
                )
            )
            continue
        if index >= len(right_spans):
            changes.append(
                DiffChange(
                    path=path,
                    left={
                        "name": left_spans[index].name,
                        "kind": str(left_spans[index].kind),
                    },
                    right=None,
                    kind="removed",
                )
            )
            continue
        changes.extend(
            _diff_span(left_spans[index], right_spans[index], path, volatile)
        )

    match_report = match_executions(left, right)
    if match_report.unmatched_left:
        changes.append(
            DiffChange(
                path="interactions.unmatched_left",
                left=[item["match_key"] for item in match_report.unmatched_left],
                right=[],
                kind="removed",
            )
        )
    if match_report.unmatched_right:
        changes.append(
            DiffChange(
                path="interactions.unmatched_right",
                left=[],
                right=[item["match_key"] for item in match_report.unmatched_right],
                kind="added",
            )
        )

    return DiffReport(
        identical=not changes and match_report.fully_matched,
        changes=changes,
        interaction_match=match_report,
        left_trace_id=left.id,
        right_trace_id=right.id,
    )


def _diff_span(
    left: Span,
    right: Span,
    path: str,
    volatile: set[str],
) -> list[DiffChange]:
    changes: list[DiffChange] = []
    if left.name != right.name:
        changes.append(
            DiffChange(path=f"{path}.name", left=left.name, right=right.name)
        )
    if str(left.kind) != str(right.kind):
        changes.append(
            DiffChange(path=f"{path}.kind", left=str(left.kind), right=str(right.kind))
        )
    if str(left.status) != str(right.status):
        changes.append(
            DiffChange(
                path=f"{path}.status",
                left=str(left.status),
                right=str(right.status),
            )
        )
    left_attrs = _safe_attrs(left.attributes, volatile)
    right_attrs = _safe_attrs(right.attributes, volatile)
    if left_attrs != right_attrs:
        changes.append(
            DiffChange(
                path=f"{path}.attributes",
                left=left_attrs,
                right=right_attrs,
            )
        )
    return changes


def _safe_attrs(attributes: Mapping[str, Any], volatile: set[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in attributes.items():
        key_text = str(key)
        lowered = key_text.lower()
        if key_text in volatile or lowered in _SENSITIVE_KEYS:
            continue
        if any(
            token in lowered for token in ("secret", "password", "token", "api_key")
        ):
            continue
        if isinstance(value, Mapping):
            result[key_text] = {"keys": sorted(str(item) for item in value)}
        elif isinstance(value, list | tuple):
            result[key_text] = {"type": type(value).__name__, "len": len(value)}
        else:
            result[key_text] = value
    return result
