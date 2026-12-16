# Quickstart

Requires **Python 3.11+**.

```bash
pip install -e .
agentreplay version
agentreplay --help
```

## Record a run

```python
from agentreplay import AgentReplay, wrap_tool

def lookup(item: str) -> dict:
    return {"item": item, "ok": True}

tool = wrap_tool(lookup, name="lookup")
client = AgentReplay()  # SQLite under .agentreplay/ by default

with client.trace("quickstart") as trace:
    print(tool(item="notebook"))
print(trace.id)
```

## Inspect from the CLI

```bash
agentreplay list
agentreplay inspect <trace-id>
agentreplay replay <trace-id>
agentreplay export <trace-id> -o trace.json
```

Use `--db path/to.db` or `--path /storage/dir` to override defaults. Add
`--json` for machine-readable output. Full command list: [CLI](cli.md).

## Offline replay (Python)

```python
from agentreplay import ReplaySession, wrap_tool

# After loading a recorded trace:
with ReplaySession.from_trace(trace):
    # wrap_tool / record_llm_call return recorded responses; no live network
    ...
```

## Examples

- [`examples/basic_recording`](../examples/basic_recording/)
- [`examples/custom_agent`](../examples/custom_agent/)
- [`examples/replay_regression`](../examples/replay_regression/)
- [`examples/openai_adapter`](../examples/openai_adapter/) (optional extra)

## Still planned

- Deeper LangChain / framework coverage
- Web dashboard

For a full path from record → fixture → pytest, see [Workflow](workflow.md).

See also [Instrumentation](instrumentation.md), [Replay](replay.md),
[Evaluation](evaluation.md), [Regression](regression.md),
[Integrations](integrations.md), [API](api.md), and [Security](security.md).
