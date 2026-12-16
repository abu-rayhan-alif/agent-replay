"""Core recording primitives (trace, span, recorder, context)."""

from __future__ import annotations

from agentreplay.core.context import (
    get_current_span,
    get_current_trace,
    reset_context,
)
from agentreplay.core.interaction import (
    REDACTION_MARKER,
    InteractionKind,
    InteractionRecord,
    build_match_key,
)
from agentreplay.core.recorder import Recorder
from agentreplay.core.schema import (
    CURRENT_SCHEMA_VERSION,
    SCHEMA_VERSION,
    SUPPORTED_SCHEMA_VERSIONS,
    validate_schema_version,
)
from agentreplay.core.span import (
    Span,
    SpanError,
    SpanEvent,
    SpanKind,
    SpanStatus,
)
from agentreplay.core.trace import Trace, TraceStatus
from agentreplay.core.types import (
    ATTR_ERROR_TYPE,
    ATTR_HTTP_METHOD,
    ATTR_HTTP_STATUS,
    ATTR_HTTP_URL,
    ATTR_LLM_MODEL,
    ATTR_LLM_PROVIDER,
    ATTR_MATCH_KEY,
    ATTR_REDACTED,
    ATTR_TOOL_NAME,
    RESERVED_ATTRIBUTE_KEYS,
    Event,
    Status,
    coerce_span_kind,
    coerce_status,
)

__all__ = [
    "ATTR_ERROR_TYPE",
    "ATTR_HTTP_METHOD",
    "ATTR_HTTP_STATUS",
    "ATTR_HTTP_URL",
    "ATTR_LLM_MODEL",
    "ATTR_LLM_PROVIDER",
    "ATTR_MATCH_KEY",
    "ATTR_REDACTED",
    "ATTR_TOOL_NAME",
    "CURRENT_SCHEMA_VERSION",
    "REDACTION_MARKER",
    "RESERVED_ATTRIBUTE_KEYS",
    "SCHEMA_VERSION",
    "SUPPORTED_SCHEMA_VERSIONS",
    "Event",
    "InteractionKind",
    "InteractionRecord",
    "Recorder",
    "Span",
    "SpanError",
    "SpanEvent",
    "SpanKind",
    "SpanStatus",
    "Status",
    "Trace",
    "TraceStatus",
    "build_match_key",
    "coerce_span_kind",
    "coerce_status",
    "get_current_span",
    "get_current_trace",
    "reset_context",
    "validate_schema_version",
]
