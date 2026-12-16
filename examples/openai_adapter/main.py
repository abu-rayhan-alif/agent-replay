"""Offline OpenAI adapter demo (AR-112) — no live network."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from agentreplay import AgentReplay, AgentReplayConfig, ReplaySession
from agentreplay.integrations.openai import instrument_openai


class _FakeCompletions:
    def __init__(self) -> None:
        self.calls = 0

    def create(self, **kwargs: Any) -> Any:
        self.calls += 1
        return SimpleNamespace(
            id="chatcmpl-demo",
            model=kwargs.get("model", "gpt-demo"),
            choices=[
                SimpleNamespace(
                    index=0,
                    message=SimpleNamespace(
                        role="assistant",
                        content="hello from recorded model",
                    ),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=5, completion_tokens=4, total_tokens=9
            ),
        )


class _FakeClient:
    def __init__(self) -> None:
        self.chat = SimpleNamespace(completions=_FakeCompletions())


def main() -> None:
    client = _FakeClient()
    instrument_openai(client)

    config = AgentReplayConfig.defaults()
    # Memory storage keeps the demo hermetic.
    ar = AgentReplay(config=config, storage_backend="memory")

    with ar.trace("openai-adapter-demo") as trace:
        with ar.span("answer"):
            live = client.chat.completions.create(
                model="gpt-demo",
                messages=[{"role": "user", "content": "hi"}],
            )
    assert live.choices[0].message.content == "hello from recorded model"
    assert client.chat.completions.calls == 1

    client.chat.completions.calls = 0
    with ReplaySession.from_trace(trace):
        replayed = client.chat.completions.create(
            model="gpt-demo",
            messages=[{"role": "user", "content": "hi"}],
        )
    assert client.chat.completions.calls == 0
    assert replayed["choices"][0]["message"]["content"] == "hello from recorded model"
    print("recorded interactions:", len(trace.interactions))
    print("offline replay ok")


if __name__ == "__main__":
    main()
