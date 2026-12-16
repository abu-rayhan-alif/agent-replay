# Offline replay

AgentReplay replays recorded external interactions without live provider calls
by default.

## Defaults

- `ReplaySession(..., allow_live=False)`
- Socket connect guard blocks accidental outbound network
- Missing `match_key` raises `ReplayError` (no silent live fallback)
- `AgentReplayConfig.allow_live_replay` defaults to `False`
- Write-path redaction remains enabled unless explicitly disabled

## Python usage

```python
from agentreplay import AgentReplay, ReplaySession, wrap_tool

def weather(city: str) -> dict:
    return {"city": city, "temp": "20C"}

tool = wrap_tool(weather, name="weather")
client = AgentReplay(storage_backend="memory")

with client.trace("run") as trace:
    tool(city="Dhaka")

# Later, offline:
live_calls = {"n": 0}

def weather_live(city: str) -> dict:
    live_calls["n"] += 1
    return {"city": city, "temp": "99C"}

tool2 = wrap_tool(weather_live, name="weather")
with ReplaySession.from_trace(trace):
    assert tool2(city="Dhaka")["temp"] == "20C"
assert live_calls["n"] == 0
```

## CLI

```bash
agentreplay replay <trace-id> --db path/to.db
```

The CLI loads the catalog offline and prints a summary. Full agent re-entry
with mocked tools uses `ReplaySession` in Python.

## Dangerous opt-in

```python
ReplaySession.from_trace(trace, allow_live=True)  # emits UserWarning
```

```bash
agentreplay replay <trace-id> --db path/to.db --allow-live
```

Prefer recorded interactions. See [Security](security.md) and repository
[SECURITY.md](../SECURITY.md).
