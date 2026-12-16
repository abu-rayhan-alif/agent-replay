# Framework integrations

AgentReplay's **core package stays vendor-agnostic**. Optional adapters live
under `agentreplay.integrations` and must be imported explicitly.

## Extras matrix

| Extra | Install | Adapter status | Notes |
| ----- | ------- | -------------- | ----- |
| *(default)* | `pip install agentreplay` | — | Core + CLI only (`typer`) |
| `openai` | `pip install 'agentreplay[openai]'` | **experimental** | Wraps `chat.completions.create` |
| `langchain` | `pip install 'agentreplay[langchain]'` | **experimental** | Minimal callback handler (LLM start/end) |
| `dev` / `docs` | `pip install 'agentreplay[dev]'` | tooling | Tests, lint, MkDocs, build/twine |

## OpenAI adapter

```python
from agentreplay import AgentReplay, ReplaySession
from agentreplay.integrations.openai import instrument_openai, require_openai

# Optional explicit check:
# require_openai()

from openai import OpenAI  # requires agentreplay[openai]

client = instrument_openai(OpenAI())
ar = AgentReplay()

with ar.trace("openai-run") as trace:
    with ar.span("answer"):
        client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "hi"}],
        )

with ReplaySession.from_trace(trace):
    # Serves the recorded response; no live network by default
    client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "hi"}],
    )
```

### Limitations (honest)

- Sync `chat.completions.create` only (no streaming / Responses API yet)
- Experimental: request/response shapes may evolve
- Persist with redaction enabled before sharing traces
- Unit tests and `examples/openai_adapter` use fakes — no live network in CI

## LangChain adapter

```python
from agentreplay import AgentReplay
from agentreplay.integrations.langchain import AgentReplayCallbackHandler

handler = AgentReplayCallbackHandler(name="langchain.llm")
ar = AgentReplay()

with ar.trace("lc-run"):
    with ar.span("chain"):
        # Pass handler into LangChain via callbacks=[handler]
        # (real LangChain invoke not shown — see example with fakes)
        ...
```

### Limitations (honest)

- Experimental callback capture for LLM start/end only
- Streaming, async callbacks, and complex agents are **untested**
- Prefer `wrap_tool` / `record_llm_call` for production-critical paths
- Tested with duck-typed fakes in CI; install `langchain-core` for real types

## Adapter interface

```python
from agentreplay.integrations import Adapter, AdapterInfo
```

Adapters implement `instrument(target)` and expose `AdapterInfo` metadata.
Missing extras raise `ImportError` with a `pip install 'agentreplay[...]'` hint.

## Examples

- [`examples/openai_adapter`](../examples/openai_adapter/)
- [`examples/langchain_adapter`](../examples/langchain_adapter/)
