# Instrumentation recipes

Stable helpers (also exported from `agentreplay`):

| API | Purpose |
| --- | ------- |
| `instrument` / `span` | Wrap functions in spans under an active trace |
| `wrap_tool` | Record tool request/response interactions with stable `match_key` |
| `record_llm_call` | Vendor-agnostic LLM span + interaction (no SDK required) |

## Record a tool

```python
from agentreplay import AgentReplay, wrap_tool

def search(query: str) -> list[str]:
    return [query]

tool = wrap_tool(search, name="search")
client = AgentReplay(storage_backend="memory")

with client.trace("demo"):
    tool(query="agentreplay")
```

## Record an LLM call without a vendor SDK

```python
from agentreplay import AgentReplay, record_llm_call

client = AgentReplay(storage_backend="memory")
with client.trace("llm-demo"):
    record_llm_call(
        name="chat",
        model="local-stub",
        request={"messages": [{"role": "user", "content": "hi"}]},
        response={"content": "hello"},
        usage={"prompt_tokens": 2, "completion_tokens": 1},
    )
```

## Decorate agent steps

```python
from agentreplay import AgentReplay, instrument

@instrument(name="plan", kind="chain")
def plan(goal: str) -> str:
    return f"plan:{goal}"

client = AgentReplay(storage_backend="memory")
with client.trace("decorated"):
    plan("demo")
```

## Replay note

When a `ReplaySession` is active, `wrap_tool` and `record_llm_call` return
recorded responses and do **not** execute live side effects (unless
`allow_live=True`, which is dangerous and warned).
