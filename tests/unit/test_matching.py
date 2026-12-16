"""Unit tests for match-key strategy (AR-062)."""

from __future__ import annotations

from agentreplay.replay.matching import compute_match_key, normalize_request


def test_match_key_stable_and_order_insensitive() -> None:
    left = compute_match_key(
        kind="tool",
        name="search",
        request={"b": 2, "a": 1, "timestamp": "noise"},
    )
    right = compute_match_key(
        kind="tool",
        name="search",
        request={"a": 1, "b": 2, "timestamp": "other"},
    )
    assert left == right
    assert left.startswith("tool:search:")


def test_explicit_id_overrides_hash() -> None:
    key = compute_match_key(
        kind="llm",
        name="chat",
        request={"prompt": "hi"},
        explicit_id="call-1",
    )
    assert key == "llm:chat:id:call-1"


def test_normalize_strips_excluded_fields() -> None:
    normalized = normalize_request(
        {"q": "x", "nonce": "1", "nested": {"request_id": "r", "ok": True}},
        exclude_fields=("q",),
    )
    assert normalized == {"nested": {"ok": True}}
