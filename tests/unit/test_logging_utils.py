"""Unit tests for internal logging helpers (AR-004)."""

from __future__ import annotations

import logging

import pytest

from agentreplay.config import AgentReplayConfig
from agentreplay.logging_utils import (
    LOGGER_NAME,
    apply_config,
    debug_logging_enabled,
    get_logger,
    log_payload_debug,
    payload_summary,
)


def test_logger_name_defaults() -> None:
    assert LOGGER_NAME == "agentreplay"
    assert get_logger().name == "agentreplay"
    assert get_logger("recorder").name == "agentreplay.recorder"
    assert get_logger("agentreplay.storage").name == "agentreplay.storage"


def test_default_config_does_not_enable_debug() -> None:
    config = AgentReplayConfig.defaults()
    assert config.log_level == "WARNING"
    assert debug_logging_enabled(config) is False


def test_apply_config_sets_library_logger_level() -> None:
    logger = get_logger()
    previous = logger.level
    try:
        apply_config(AgentReplayConfig(log_level="ERROR"))
        assert logger.level == logging.ERROR
        apply_config(AgentReplayConfig(log_level="DEBUG"))
        assert logger.level == logging.DEBUG
    finally:
        logger.setLevel(previous)


def test_payload_summary_omits_values() -> None:
    summary = payload_summary({"api_key": "sk-secret", "prompt": "do not leak", "n": 1})
    assert "sk-secret" not in summary
    assert "do not leak" not in summary
    assert "api_key" in summary
    assert "prompt" in summary
    assert summary.startswith("<dict")


def test_payload_summary_collections_and_strings() -> None:
    assert "n=3" in payload_summary([1, 2, 3])
    assert "len=11" in payload_summary("hello world")
    assert payload_summary(None) == "<None>"
    assert "int" in payload_summary(42)


def test_log_payload_debug_silent_at_default_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = get_logger("test_silent")
    config = AgentReplayConfig.defaults()
    apply_config(config)

    with caplog.at_level(logging.DEBUG, logger=logger.name):
        log_payload_debug(
            logger,
            "captured tool result",
            {"api_key": "sk-secret", "output": "confidential"},
            config=config,
        )

    assert caplog.records == []


def test_log_payload_debug_emits_summary_only_when_debug_enabled(
    caplog: pytest.LogCaptureFixture,
) -> None:
    logger = get_logger("test_debug")
    config = AgentReplayConfig(log_level="DEBUG")
    apply_config(config)

    payload = {"token": "secret-token", "body": "private text"}
    with caplog.at_level(logging.DEBUG, logger=logger.name):
        log_payload_debug(logger, "interaction", payload, config=config)

    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelno == logging.DEBUG
    assert "interaction" in record.getMessage()
    assert "secret-token" not in record.getMessage()
    assert "private text" not in record.getMessage()
    assert "token" in record.getMessage()


def test_info_logger_calls_do_not_include_payload_helper_side_channel(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Ensure helpers never emit payload lines at INFO."""
    logger = get_logger("test_info")
    config = AgentReplayConfig(log_level="INFO")
    apply_config(config)

    with caplog.at_level(logging.INFO, logger=logger.name):
        logger.info("status ok")
        log_payload_debug(
            logger,
            "should not appear",
            {"password": "hunter2"},
            config=config,
        )

    messages = [record.getMessage() for record in caplog.records]
    assert messages == ["status ok"]
    assert all("hunter2" not in message for message in messages)


def test_logging_utils_not_in_public_all() -> None:
    import agentreplay

    assert "get_logger" not in agentreplay.__all__
    assert "logging_utils" not in agentreplay.__all__
