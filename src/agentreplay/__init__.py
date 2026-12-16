"""AgentReplay — record, replay, debug, and test AI agents."""

from __future__ import annotations

from agentreplay.client import AgentReplay
from agentreplay.config import AgentReplayConfig
from agentreplay.core import (
    SCHEMA_VERSION,
    Event,
    InteractionKind,
    InteractionRecord,
    Recorder,
    Span,
    SpanError,
    SpanEvent,
    SpanKind,
    SpanStatus,
    Status,
    Trace,
    TraceStatus,
    build_match_key,
    get_current_span,
    get_current_trace,
    validate_schema_version,
)
from agentreplay.debugging import (
    DebugReport,
    DiffReport,
    debug_report,
    diff_traces,
    match_executions,
    summarize_trace,
)
from agentreplay.evaluation import (
    EvaluationReport,
    EvaluationResult,
    run_evaluators,
)
from agentreplay.exceptions import (
    AgentReplayError,
    ConfigError,
    EvaluationError,
    InstrumentationError,
    ReplayError,
    StorageError,
)
from agentreplay.instrumentation import instrument, record_llm_call, wrap_tool
from agentreplay.replay import ReplayResult, ReplaySession
from agentreplay.security import RedactionPolicy, redact
from agentreplay.testing import (
    assert_span_present,
    assert_status_ok,
    load_trace_fixture,
    run_regression_suite,
)

__all__ = [
    "SCHEMA_VERSION",
    "AgentReplay",
    "AgentReplayConfig",
    "AgentReplayError",
    "ConfigError",
    "DebugReport",
    "DiffReport",
    "EvaluationError",
    "EvaluationReport",
    "EvaluationResult",
    "Event",
    "InstrumentationError",
    "InteractionKind",
    "InteractionRecord",
    "Recorder",
    "RedactionPolicy",
    "ReplayError",
    "ReplayResult",
    "ReplaySession",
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
    "assert_span_present",
    "assert_status_ok",
    "build_match_key",
    "debug_report",
    "diff_traces",
    "get_current_span",
    "get_current_trace",
    "instrument",
    "load_trace_fixture",
    "match_executions",
    "record_llm_call",
    "redact",
    "run_evaluators",
    "run_regression_suite",
    "summarize_trace",
    "validate_schema_version",
    "wrap_tool",
]

__version__ = "0.1.0"
