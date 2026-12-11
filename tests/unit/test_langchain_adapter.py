"""LangChain adapter tests with fakes (no langchain install required) (AR-113)."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import InstrumentationError
from agentreplay.integrations.langchain import (
    LANGCHAIN_ADAPTER_INFO,
    AgentReplayCallbackHandler,
    LangChainAdapter,
)


def test_callback_records_llm_round_trip() -> None:
    handler = AgentReplayCallbackHandler(name="langchain.llm")
    run_id = uuid4()
    recorder = Recorder()
    with recorder.trace("lc-demo") as trace:
        with recorder.span("chain"):
            handler.on_llm_start(
                {"name": "FakeLLM"},
                ["hello"],
                run_id=run_id,
                metadata={"ls_model_name": "fake-model"},
            )
            handler.on_llm_end(
                SimpleNamespace(
                    generations=[[SimpleNamespace(text="world", message=None)]]
                ),
                run_id=run_id,
            )
    assert len(trace.interactions) == 1
    assert trace.interactions[0].name == "langchain.llm"
    assert trace.interactions[0].response == {"content": "world"}


def test_callback_noop_without_trace() -> None:
    handler = AgentReplayCallbackHandler()
    run_id = uuid4()
    handler.on_llm_start({"name": "x"}, ["p"], run_id=run_id)
    assert handler.on_llm_end(SimpleNamespace(generations=[]), run_id=run_id) is None


def test_adapter_info_and_instrument() -> None:
    assert LANGCHAIN_ADAPTER_INFO.extra == "langchain"
    adapter = LangChainAdapter()
    handler = adapter.instrument()
    assert isinstance(handler, AgentReplayCallbackHandler)
    with pytest.raises(InstrumentationError):
        adapter.instrument(object())
