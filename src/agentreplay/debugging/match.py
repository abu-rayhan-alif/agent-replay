"""Execution matching between two traces (AR-071)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from agentreplay.core.interaction import InteractionRecord
from agentreplay.core.trace import Trace

__all__ = ["ExecutionMatchReport", "MatchedPair", "match_executions"]


@dataclass(slots=True)
class MatchedPair:
    """Aligned interaction pair (payload-free)."""

    match_key: str
    left_index: int
    right_index: int
    left_name: str
    right_name: str
    left_kind: str
    right_kind: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "match_key": self.match_key,
            "left_index": self.left_index,
            "right_index": self.right_index,
            "left_name": self.left_name,
            "right_name": self.right_name,
            "left_kind": self.left_kind,
            "right_kind": self.right_kind,
        }


@dataclass(slots=True)
class ExecutionMatchReport:
    """Result of aligning interaction sequences from two traces."""

    matched: list[MatchedPair] = field(default_factory=list)
    unmatched_left: list[dict[str, Any]] = field(default_factory=list)
    unmatched_right: list[dict[str, Any]] = field(default_factory=list)

    @property
    def fully_matched(self) -> bool:
        return not self.unmatched_left and not self.unmatched_right

    def to_dict(self) -> dict[str, Any]:
        return {
            "matched": [item.to_dict() for item in self.matched],
            "unmatched_left": list(self.unmatched_left),
            "unmatched_right": list(self.unmatched_right),
            "fully_matched": self.fully_matched,
        }


def _interactions(trace: Trace) -> list[InteractionRecord]:
    items: list[InteractionRecord] = []
    for item in trace.interactions:
        if isinstance(item, InteractionRecord):
            items.append(item)
    return items


def _summary(index: int, record: InteractionRecord) -> dict[str, Any]:
    return {
        "index": index,
        "match_key": record.match_key,
        "name": record.name,
        "kind": str(record.kind),
        # Intentionally omit request/response payloads.
    }


def match_executions(
    left: Trace,
    right: Trace,
    *,
    positional_fallback: bool = True,
) -> ExecutionMatchReport:
    """Align interactions by ``match_key`` (FIFO), optionally by position.

    Primary strategy: for each left interaction, consume the next unused right
    interaction with the same ``match_key``. Remaining items are unmatched.
    When ``positional_fallback`` is true, leftover pairs at the same index with
    differing keys are still reported as unmatched (not forced into a match).
    """
    left_items = _interactions(left)
    right_items = _interactions(right)
    used_right: set[int] = set()
    matched: list[MatchedPair] = []

    right_by_key: dict[str, list[int]] = {}
    for index, record in enumerate(right_items):
        right_by_key.setdefault(record.match_key, []).append(index)

    for left_index, left_record in enumerate(left_items):
        candidates = right_by_key.get(left_record.match_key, [])
        right_index: int | None = None
        for candidate in candidates:
            if candidate not in used_right:
                right_index = candidate
                break
        if right_index is None:
            continue
        used_right.add(right_index)
        right_record = right_items[right_index]
        matched.append(
            MatchedPair(
                match_key=left_record.match_key,
                left_index=left_index,
                right_index=right_index,
                left_name=left_record.name,
                right_name=right_record.name,
                left_kind=str(left_record.kind),
                right_kind=str(right_record.kind),
            )
        )

    matched_left = {pair.left_index for pair in matched}
    unmatched_left = [
        _summary(index, record)
        for index, record in enumerate(left_items)
        if index not in matched_left
    ]
    unmatched_right = [
        _summary(index, record)
        for index, record in enumerate(right_items)
        if index not in used_right
    ]

    if positional_fallback:
        # Documented no-op beyond reporting leftovers; keys already preferred.
        pass

    return ExecutionMatchReport(
        matched=matched,
        unmatched_left=unmatched_left,
        unmatched_right=unmatched_right,
    )


def interaction_keys(trace: Trace) -> Sequence[str]:
    """Return ordered match_key list for a trace."""
    return [record.match_key for record in _interactions(trace)]
