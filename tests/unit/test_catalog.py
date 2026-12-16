"""Unit tests for InteractionCatalog (AR-061)."""

from __future__ import annotations

import pytest

from agentreplay.core.interaction import InteractionRecord
from agentreplay.exceptions import ReplayError
from agentreplay.replay.catalog import DuplicateMatchKeyPolicy, InteractionCatalog


def _record(key: str, response: object) -> InteractionRecord:
    return InteractionRecord.create(
        span_id="span",
        name="tool",
        request={"k": key},
        response=response,
        kind="tool",
        match_key=key,
    )


def test_catalog_fifo_duplicates() -> None:
    catalog = InteractionCatalog.from_interactions(
        [_record("k", "first"), _record("k", "second")]
    )
    assert catalog.duplicate_counts["k"] == 2
    assert catalog.consume("k").response == "first"
    assert catalog.consume("k").response == "second"
    with pytest.raises(ReplayError):
        catalog.consume("k")


def test_catalog_error_policy_rejects_duplicates() -> None:
    with pytest.raises(ReplayError, match="Duplicate"):
        InteractionCatalog.from_interactions(
            [_record("k", 1), _record("k", 2)],
            policy=DuplicateMatchKeyPolicy(mode="error"),
        )
