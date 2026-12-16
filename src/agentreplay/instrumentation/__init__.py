"""Instrumentation helpers for decorating functions and wrapping tools."""

from __future__ import annotations

from agentreplay.instrumentation.decorators import instrument, span
from agentreplay.instrumentation.llm import record_llm_call
from agentreplay.instrumentation.tools import wrap_tool

__all__ = ["instrument", "record_llm_call", "span", "wrap_tool"]
