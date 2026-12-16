"""Unit tests for AgentReplay configuration (AR-002)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentreplay.config import (
    DEFAULT_LOG_LEVEL,
    DEFAULT_SQLITE_FILENAME,
    DEFAULT_STORAGE_DIRNAME,
    ENV_ALLOW_LIVE_REPLAY,
    ENV_LOG_LEVEL,
    ENV_REDACTION_ENABLED,
    ENV_SQLITE_PATH,
    ENV_STORAGE_DIR,
    AgentReplayConfig,
    ConfigError,
)


def test_defaults_are_safe() -> None:
    config = AgentReplayConfig.defaults()

    assert config.storage_dir == Path(DEFAULT_STORAGE_DIRNAME)
    assert config.sqlite_path is None
    assert config.redaction_enabled is True
    assert config.allow_live_replay is False
    assert config.log_level == DEFAULT_LOG_LEVEL
    assert config.resolved_sqlite_path.name == DEFAULT_SQLITE_FILENAME


def test_from_env_with_empty_mapping_returns_defaults() -> None:
    config = AgentReplayConfig.from_env({})
    assert config == AgentReplayConfig.defaults()


def test_from_env_overrides_storage_and_flags(tmp_path: Path) -> None:
    storage = tmp_path / "traces"
    sqlite = tmp_path / "custom.db"
    env = {
        ENV_STORAGE_DIR: str(storage),
        ENV_SQLITE_PATH: str(sqlite),
        ENV_REDACTION_ENABLED: "false",
        ENV_ALLOW_LIVE_REPLAY: "true",
        ENV_LOG_LEVEL: "debug",
    }

    config = AgentReplayConfig.from_env(env)

    assert config.storage_dir == storage
    assert config.sqlite_path == sqlite
    assert config.redaction_enabled is False
    assert config.allow_live_replay is True
    assert config.log_level == "DEBUG"
    assert config.resolved_storage_dir == storage.resolve()
    assert config.resolved_sqlite_path == sqlite.resolve()


def test_bool_env_parsing() -> None:
    cases: list[tuple[str, bool]] = [
        ("1", True),
        ("true", True),
        ("YES", True),
        ("on", True),
        ("0", False),
        ("false", False),
        ("No", False),
        ("OFF", False),
    ]
    for raw, expected in cases:
        config = AgentReplayConfig.from_env({ENV_REDACTION_ENABLED: raw})
        assert config.redaction_enabled is expected, raw


def test_invalid_bool_raises_config_error() -> None:
    with pytest.raises(ConfigError, match="Invalid boolean"):
        AgentReplayConfig.from_env({ENV_ALLOW_LIVE_REPLAY: "maybe"})


def test_empty_storage_dir_env_raises() -> None:
    with pytest.raises(ConfigError, match="must not be empty"):
        AgentReplayConfig.from_env({ENV_STORAGE_DIR: "   "})


def test_invalid_log_level_raises() -> None:
    with pytest.raises(ConfigError, match="Invalid log level"):
        AgentReplayConfig(log_level="VERBOSE")


def test_from_env_overlays_base_config(tmp_path: Path) -> None:
    base = AgentReplayConfig(
        storage_dir=tmp_path / "base",
        redaction_enabled=False,
        log_level="INFO",
    )
    config = AgentReplayConfig.from_env(
        {ENV_LOG_LEVEL: "ERROR"},
        base=base,
    )

    assert config.storage_dir == tmp_path / "base"
    assert config.redaction_enabled is False
    assert config.log_level == "ERROR"


def test_safe_dict_contains_no_secret_fields() -> None:
    config = AgentReplayConfig.defaults()
    payload = config.safe_dict()

    assert "api_key" not in payload
    assert "token" not in payload
    assert "password" not in payload
    assert "secret" not in payload
    assert payload["redaction_enabled"] is True
    assert payload["allow_live_replay"] is False
    assert isinstance(payload["storage_dir"], str)


def test_config_is_frozen() -> None:
    config = AgentReplayConfig.defaults()
    with pytest.raises(AttributeError):
        config.redaction_enabled = False  # type: ignore[misc]


def test_default_sqlite_path_under_storage_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    config = AgentReplayConfig.defaults()

    assert (
        config.resolved_sqlite_path
        == (tmp_path / DEFAULT_STORAGE_DIRNAME / DEFAULT_SQLITE_FILENAME).resolve()
    )
