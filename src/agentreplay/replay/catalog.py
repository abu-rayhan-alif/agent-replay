"""Indexed catalog of InteractionRecords for replay lookup (AR-061)."""

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field

from agentreplay.core.interaction import InteractionRecord
from agentreplay.core.trace import Trace
from agentreplay.exceptions import ReplayError
from agentreplay.logging_utils import get_logger

__all__ = ["DuplicateMatchKeyPolicy", "InteractionCatalog"]

_logger = get_logger("replay.catalog")


@dataclass(frozen=True, slots=True)
class DuplicateMatchKeyPolicy:
    """How to handle multiple interactions sharing a match_key.

    Default is ``sequence``: keep insertion order and consume FIFO during
    replay (supports repeated identical tool calls). ``error`` rejects
    duplicates when the catalog is built.
    """

    mode: str = "sequence"  # sequence | error


@dataclass(slots=True)
class InteractionCatalog:
    """match_key → ordered queue of recorded interactions."""

    _queues: dict[str, deque[InteractionRecord]] = field(default_factory=dict)
    _order: list[str] = field(default_factory=list)
    _consumed: list[str] = field(default_factory=list)
    _missing: list[str] = field(default_factory=list)
    _duplicates: dict[str, int] = field(default_factory=dict)
    policy: DuplicateMatchKeyPolicy = field(default_factory=DuplicateMatchKeyPolicy)

    @classmethod
    def from_trace(
        cls,
        trace: Trace,
        *,
        policy: DuplicateMatchKeyPolicy | None = None,
    ) -> InteractionCatalog:
        return cls.from_interactions(trace.interactions, policy=policy)

    @classmethod
    def from_interactions(
        cls,
        interactions: Sequence[InteractionRecord] | Iterable[InteractionRecord],
        *,
        policy: DuplicateMatchKeyPolicy | None = None,
    ) -> InteractionCatalog:
        catalog = cls(policy=policy or DuplicateMatchKeyPolicy())
        counts: dict[str, int] = defaultdict(int)
        for record in interactions:
            key = record.match_key
            if not key:
                raise ReplayError("Interaction is missing match_key.")
            counts[key] += 1
            if key not in catalog._queues:
                catalog._queues[key] = deque()
                catalog._order.append(key)
            catalog._queues[key].append(record)
        catalog._duplicates = {key: count for key, count in counts.items() if count > 1}
        if catalog.policy.mode == "error" and catalog._duplicates:
            keys = ", ".join(sorted(catalog._duplicates))
            raise ReplayError(
                f"Duplicate match_key values are not allowed by policy: {keys}"
            )
        if catalog._duplicates:
            _logger.debug(
                "catalog has duplicate match_keys (FIFO): %s",
                sorted(catalog._duplicates),
            )
        return catalog

    def lookup(self, match_key: str) -> InteractionRecord:
        """Peek at the next unused record for ``match_key`` without consuming."""
        queue = self._queues.get(match_key)
        if not queue:
            raise ReplayError(f"No recorded interaction for match_key: {match_key!r}")
        return queue[0]

    def consume(self, match_key: str) -> InteractionRecord:
        """Pop the next recorded interaction for ``match_key`` (FIFO)."""
        queue = self._queues.get(match_key)
        if not queue:
            self._missing.append(match_key)
            raise ReplayError(f"No recorded interaction for match_key: {match_key!r}")
        record = queue.popleft()
        self._consumed.append(match_key)
        return record

    def remaining(self) -> Mapping[str, int]:
        return {key: len(queue) for key, queue in self._queues.items() if queue}

    def remaining_records(self) -> list[InteractionRecord]:
        leftover: list[InteractionRecord] = []
        for key in self._order:
            leftover.extend(self._queues.get(key, ()))
        return leftover

    @property
    def consumed_keys(self) -> list[str]:
        return list(self._consumed)

    @property
    def missing_keys(self) -> list[str]:
        return list(self._missing)

    @property
    def duplicate_counts(self) -> Mapping[str, int]:
        return dict(self._duplicates)

    def __len__(self) -> int:
        return sum(len(queue) for queue in self._queues.values())

    def __iter__(self) -> Iterator[InteractionRecord]:
        for key in self._order:
            yield from self._queues.get(key, ())
