# Regression testing and pytest

AgentReplay stores golden traces as schema-versioned JSON fixtures and compares
new runs with payload-free diffs and offline replay.

## Fixture workflow

```python
from agentreplay.testing import load_trace_fixture, save_trace_fixture

baseline = load_trace_fixture("golden-basic", root="tests/fixtures")

# Explicit golden updates only — never implicit, never in CI:
save_trace_fixture("golden-basic", trace, root="tests/fixtures", update=True)
```

Missing baselines and unsupported `schema_version` values raise `StorageError`
with clear messages. Fixture writes scan for common secret patterns.

## Assertions

```python
from agentreplay.testing import (
    assert_status_ok,
    assert_span_present,
    assert_interactions_match_fixture,
    assert_traces_equivalent,
)

assert_status_ok(trace)
assert_span_present(trace, "work")
assert_interactions_match_fixture(actual, baseline)
assert_traces_equivalent(actual, baseline)  # uses diff_traces
```

## Pytest plugin

Entry point: `agentreplay.testing.plugin` (`pytest11`).

Fixtures:

| Fixture | Purpose |
| ------- | ------- |
| `agentreplay_config` | Isolated config (redaction on, live replay off) |
| `agentreplay_storage` | In-memory storage |
| `agentreplay_fixture_root` | Fixture directory |
| `load_agentreplay_fixture` | `load(name) -> Trace` |
| `save_agentreplay_fixture` | Requires `--agentreplay-update-goldens` |
| `agentreplay_update_goldens` | Bool flag from CLI |

```bash
pytest -m agentreplay
pytest --agentreplay-fixtures tests/fixtures
# Dangerous / local only:
pytest --agentreplay-update-goldens
```

## Suite runner (CI)

```python
from agentreplay.testing import run_regression_suite
from agentreplay.evaluation import TraceSucceeded

result = run_regression_suite("tests/fixtures", evaluators=[TraceSucceeded()])
assert result.passed
print(result.to_dict())  # machine-readable, payload-free
```

`allow_live` is rejected for regression suites. Exit nonzero from pytest when
assertions fail.

## Example

See [`examples/replay_regression`](../examples/replay_regression/).
