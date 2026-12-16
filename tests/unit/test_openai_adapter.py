"""Unit tests for OpenAI adapter with fakes (no live network) (AR-112)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from agentreplay.core.recorder import Recorder
from agentreplay.exceptions import InstrumentationError
from agentreplay.integrations.openai import instrument_openai
from agentreplay.replay import ReplaySession


class _FakeCompletions:
    def __init__(self) -> None:
        self.calls = 0

    def create(self, **kwargs: Any) -> Any:
        self.calls += 1
        return SimpleNamespace(
            id="chatcmpl-1",
            model=kwargs.get("model", "gpt-test"),
            choices=[
                SimpleNamespace(
                    index=0,
                    message=SimpleNamespace(role="assistant", content="pong"),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(prompt_tokens=3, completion_tokens=1, total_tokens=4),
        )


class _FakeChat:
    def __init__(self) -> None:
        self.completions = _FakeCompletions()


class _FakeClient:
    def __init__(self) -> None:
        self.chat = _FakeChat()


def test_instrument_records_and_replays_offline() -> None:
    client = _FakeClient()
    instrument_openai(client, name="openai.chat.completions")

    recorder = Recorder()
    with recorder.trace("openai-demo") as trace:
        with recorder.span("agent"):
            result = client.chat.completions.create(
                model="gpt-test",
                messages=[{"role": "user", "content": "ping"}],
            )
    assert result.choices[0].message.content == "pong"
    assert client.chat.completions.calls == 1
    assert len(trace.interactions) == 1
    assert (
        trace.interactions[0].kind.value == "llm"
        or str(trace.interactions[0].kind) == "llm"
    )

    # Offline replay must not call the fake create again.
    client.chat.completions.calls = 0
    with ReplaySession.from_trace(trace):
        replayed = client.chat.completions.create(
            model="gpt-test",
            messages=[{"role": "user", "content": "ping"}],
        )
    assert client.chat.completions.calls == 0
    assert isinstance(replayed, dict)
    assert replayed["choices"][0]["message"]["content"] == "pong"


def test_instrument_is_idempotent() -> None:
    client = _FakeClient()
    instrument_openai(client)
    first = client.chat.completions.create
    instrument_openai(client)
    assert client.chat.completions.create is first


def test_instrument_rejects_bad_client() -> None:
    with pytest.raises(InstrumentationError):
        instrument_openai(None)
    with pytest.raises(InstrumentationError):
        instrument_openai(SimpleNamespace())
