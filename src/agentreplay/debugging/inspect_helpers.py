"""Pure Trace inspection helpers (AR-070)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from agentreplay.core.span import Span
from agentreplay.core.trace import Trace
from agentreplay.core.types import Status

__all__ = [
    "SpanNode",
    "TraceSummary",
    "error_spans",
    "find_spans_by_name",
    "span_path",
    "span_tree",
    "summarize_trace",
]


@dataclass(slots=True)
class SpanNode:
    """One node in a depth-first span tree."""

    span: Span
    children: list[SpanNode] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.span.id

    @property
    def name(self) -> str:
        return self.span.name


@dataclass(slots=True)
class TraceSummary:
    """Compact, payload-free summary of a Trace."""

    trace_id: str
    name: str
    status: Status
    span_count: int
    interaction_count: int
    error_span_count: int
    root_span_names: list[str]
    error_span_names: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "name": self.name,
            "status": str(self.status),
            "span_count": self.span_count,
            "interaction_count": self.interaction_count,
            "error_span_count": self.error_span_count,
            "root_span_names": list(self.root_span_names),
            "error_span_names": list(self.error_span_names),
        }


def _as_spans(trace: Trace) -> list[Span]:
    spans: list[Span] = []
    for item in trace.spans:
        if isinstance(item, Span):
            spans.append(item)
    return spans


def span_tree(trace: Trace) -> list[SpanNode]:
    """Build a stable depth-first span forest (roots ordered by appearance)."""
    spans = _as_spans(trace)
    by_parent: dict[str | None, list[Span]] = {}
    for span in spans:
        by_parent.setdefault(span.parent_span_id, []).append(span)

    def build(parent_id: str | None) -> list[SpanNode]:
        nodes: list[SpanNode] = []
        for span in by_parent.get(parent_id, []):
            nodes.append(SpanNode(span=span, children=build(span.id)))
        return nodes

    return build(None)


def error_spans(trace: Trace) -> list[Span]:
    """Return spans with error status in trace order."""
    return [span for span in _as_spans(trace) if span.status == Status.ERROR]


def find_spans_by_name(trace: Trace, name: str) -> list[Span]:
    """Return spans whose name equals ``name`` (exact match)."""
    return [span for span in _as_spans(trace) if span.name == name]


def span_path(trace: Trace, span_id: str) -> list[str]:
    """Return root→leaf span names for ``span_id`` (empty if missing)."""
    spans = {span.id: span for span in _as_spans(trace)}
    current = spans.get(span_id)
    if current is None:
        return []
    path: list[str] = []
    seen: set[str] = set()
    while current is not None:
        if current.id in seen:
            break
        seen.add(current.id)
        path.append(current.name)
        parent_id = current.parent_span_id
        current = spans.get(parent_id) if parent_id else None
    path.reverse()
    return path


def summarize_trace(trace: Trace) -> TraceSummary:
    """Summarize a trace without including request/response payloads."""
    spans = _as_spans(trace)
    roots = [span.name for span in spans if span.parent_span_id is None]
    errors = error_spans(trace)
    return TraceSummary(
        trace_id=trace.id,
        name=trace.name,
        status=trace.status,
        span_count=len(spans),
        interaction_count=len(trace.interactions),
        error_span_count=len(errors),
        root_span_names=roots,
        error_span_names=[span.name for span in errors],
    )


def iter_span_nodes(nodes: Sequence[SpanNode]) -> Iterable[SpanNode]:
    """Depth-first walk of a span forest."""
    for node in nodes:
        yield node
        yield from iter_span_nodes(node.children)
