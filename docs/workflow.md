# End-to-end developer workflow

A practical path from first recording to offline regression.

## 1. Install

```bash
pip install -e ".[dev]"
agentreplay version
```

## 2. Record a local tool call

```python
from agentreplay import AgentReplay, wrap_tool

def lookup(item: str) -> dict:
    return {"item": item, "ok": True}

tool = wrap_tool(lookup, name="lookup")
client = AgentReplay()

with client.trace("demo") as trace:
    with client.span("work"):
        print(tool(item="notebook"))
print(trace.id)
```

## 3. Inspect via CLI

```bash
agentreplay list
agentreplay inspect <trace-id>
```

## 4. Replay offline

```python
from agentreplay import ReplaySession, wrap_tool

tool = wrap_tool(lookup, name="lookup")
with ReplaySession.from_trace(trace):
    assert tool(item="notebook")["ok"] is True
```

## 5. Export a golden fixture

```bash
agentreplay export <trace-id> -o tests/fixtures/demo.json
```

Or from pytest helpers:

```python
from agentreplay.testing import save_trace_fixture
save_trace_fixture("demo", trace, root="tests/fixtures", update=True)
```

## 6. Assert in pytest

```python
import pytest
from agentreplay.testing import load_trace_fixture, assert_status_ok, assert_span_present

@pytest.mark.agentreplay
def test_demo_fixture():
    baseline = load_trace_fixture("demo", root="tests/fixtures")
    assert_status_ok(baseline)
    assert_span_present(baseline, "work")
```

## 7. Diff / eval

```bash
agentreplay diff <baseline-id> <current-id>
agentreplay eval <trace-id>
```

## Related docs

- [Quickstart](quickstart.md)
- [CLI](cli.md)
- [Replay](replay.md)
- [Regression](regression.md)
- [Integrations](integrations.md)
