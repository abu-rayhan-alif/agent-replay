"""Offline LangChain callback demo (AR-113) — no live network."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from agentreplay import AgentReplay, AgentReplayConfig
from agentreplay.integrations.langchain import AgentReplayCallbackHandler


def main() -> None:
    handler = AgentReplayCallbackHandler(name="langchain.llm")
    ar = AgentReplay(
        config=AgentReplayConfig.defaults(),
        storage_backend="memory",
    )
    run_id = uuid4()
    with ar.trace("langchain-adapter-demo") as trace:
        with ar.span("chain"):
            handler.on_llm_start(
                {"name": "FakeLLM"},
                ["ping"],
                run_id=run_id,
                metadata={"ls_model_name": "fake"},
            )
            handler.on_llm_end(
                SimpleNamespace(
                    generations=[[SimpleNamespace(text="pong", message=None)]]
                ),
                run_id=run_id,
            )
    assert len(trace.interactions) == 1
    print("recorded:", trace.interactions[0].response)
    print("offline langchain callback demo ok")


if __name__ == "__main__":
    main()
