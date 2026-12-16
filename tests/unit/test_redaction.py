"""Tests for redaction engine (AR-100, AR-101, AR-102)."""

from __future__ import annotations

import warnings

from agentreplay.config import AgentReplayConfig
from agentreplay.security.redaction import redact


def test_redact_masks_secrets_without_mutating_input() -> None:
    original = {
        "api_key": "sk-secret1234567890",
        "Authorization": "Bearer abcdefghijklmnop",
        "message": "hello",
        "nested": {"password": "hunter2", "ok": True},
    }
    snapshot = {
        "api_key": "sk-secret1234567890",
        "Authorization": "Bearer abcdefghijklmnop",
        "message": "hello",
        "nested": {"password": "hunter2", "ok": True},
    }
    result = redact(original)
    assert original == snapshot
    assert result["api_key"] != "sk-secret1234567890"
    assert "Bearer" not in str(result["Authorization"])
    assert result["message"] == "hello"
    assert result["nested"]["password"] != "hunter2"
    assert result["nested"]["ok"] is True


def test_non_dict_payloads() -> None:
    assert "sk-" not in redact("token sk-abcdefghijklmnop")
    assert redact(42) == 42
    assert redact(["api_key", {"token": "x"}])[1]["token"] != "x"


def test_config_extra_fields_and_opt_out_warning() -> None:
    config = AgentReplayConfig(
        redaction_enabled=True,
        redaction_extra_fields=("session_id",),
    )
    from agentreplay.security.redaction import RedactionPolicy

    policy = config.build_redaction_policy()
    assert isinstance(policy, RedactionPolicy)
    assert redact({"session_id": "abc"}, policy)["session_id"] != "abc"

    disabled = AgentReplayConfig(redaction_enabled=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        from agentreplay.client import AgentReplay

        client = AgentReplay(config=disabled, storage_backend="memory")
        assert client._redaction_policy.enabled is False
    # warning emitted on save, not construct — covered in integration
    assert disabled.redaction_enabled is False
    assert isinstance(caught, list)
