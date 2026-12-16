"""Unit tests for the public exception hierarchy (AR-003)."""

from __future__ import annotations

import agentreplay
from agentreplay import (
    AgentReplayConfig,
    AgentReplayError,
    ConfigError,
    EvaluationError,
    InstrumentationError,
    ReplayError,
    StorageError,
)
from agentreplay.config import ConfigError as ConfigErrorFromConfig
from agentreplay.exceptions import AgentReplayError as AgentReplayErrorDirect


def test_base_exception_is_exception_subclass() -> None:
    assert issubclass(AgentReplayError, Exception)
    err = AgentReplayError("boom")
    assert str(err) == "boom"


def test_config_error_inheritance() -> None:
    assert issubclass(ConfigError, AgentReplayError)
    assert issubclass(ConfigError, ValueError)
    err = ConfigError("bad config")
    assert isinstance(err, AgentReplayError)
    assert isinstance(err, ValueError)
    assert isinstance(err, Exception)


def test_subsystem_errors_inherit_base_only() -> None:
    for cls in (StorageError, ReplayError, EvaluationError, InstrumentationError):
        assert issubclass(cls, AgentReplayError)
        assert not issubclass(cls, ValueError)
        assert isinstance(cls("x"), AgentReplayError)


def test_catch_base_handles_subclasses() -> None:
    raised: list[type[AgentReplayError]] = []
    for cls in (
        ConfigError,
        StorageError,
        ReplayError,
        EvaluationError,
        InstrumentationError,
    ):
        try:
            raise cls("fail")
        except AgentReplayError:
            raised.append(cls)
    assert raised == [
        ConfigError,
        StorageError,
        ReplayError,
        EvaluationError,
        InstrumentationError,
    ]


def test_package_root_exports_include_required_symbols() -> None:
    required = {
        "SCHEMA_VERSION",
        "AgentReplayConfig",
        "AgentReplayError",
        "ConfigError",
        "EvaluationError",
        "Event",
        "InstrumentationError",
        "InteractionKind",
        "InteractionRecord",
        "ReplayError",
        "Span",
        "SpanError",
        "SpanEvent",
        "SpanKind",
        "SpanStatus",
        "Status",
        "StorageError",
        "Trace",
        "TraceStatus",
        "__version__",
        "build_match_key",
        "validate_schema_version",
    }
    assert required <= set(agentreplay.__all__)
    for name in agentreplay.__all__:
        assert hasattr(agentreplay, name)


def test_client_is_exported() -> None:
    assert "AgentReplay" in agentreplay.__all__


def test_config_error_reexported_from_config_module() -> None:
    assert ConfigErrorFromConfig is ConfigError
    assert ConfigErrorFromConfig is agentreplay.ConfigError


def test_exceptions_module_symbols_stable() -> None:
    assert AgentReplayErrorDirect is AgentReplayError


def test_config_still_raises_shared_config_error() -> None:
    try:
        AgentReplayConfig.from_env({"AGENTREPLAY_LOG_LEVEL": "VERBOSE"})
    except ConfigError as err:
        assert isinstance(err, AgentReplayError)
        assert isinstance(err, ValueError)
    else:
        raise AssertionError("expected ConfigError")
