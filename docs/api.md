# API reference

Curated public surface for AgentReplay. Symbols listed here match
`agentreplay.__all__`. Prefer package-root imports.

```python
from agentreplay import AgentReplay, wrap_tool, ReplaySession
```

Private or internal modules (`logging_utils`, storage backends, CLI internals)
are not part of the supported API.

## Client and configuration

| Symbol | Purpose |
| ------ | ------- |
| `AgentReplay` | High-level record / persist client |
| `AgentReplayConfig` | Local-first configuration (`AGENTREPLAY_*` env) |
| `ConfigError` | Invalid configuration |

## Core models

| Symbol | Purpose |
| ------ | ------- |
| `Trace`, `Span`, `InteractionRecord` | Execution models |
| `Event` / `SpanEvent` | Timed span events |
| `Status` / `TraceStatus` / `SpanStatus` | `unset` / `ok` / `error` |
| `SpanKind`, `InteractionKind` | Classification enums |
| `SpanError` | Structured span error |
| `SCHEMA_VERSION`, `validate_schema_version` | Persistence schema |
| `Recorder` | Low-level recording engine |
| `get_current_trace`, `get_current_span` | Context helpers |
| `build_match_key` | Stable replay match key |

## Instrumentation

| Symbol | Purpose |
| ------ | ------- |
| `instrument` | Function decorator |
| `wrap_tool` | Tool wrapper with record/replay |
| `record_llm_call` | Vendor-agnostic LLM interaction helper |

## Replay

| Symbol | Purpose |
| ------ | ------- |
| `ReplaySession` | Offline replay context (fail-closed) |
| `ReplayResult` | Replay outcome summary |
| `ReplayError` | Replay failures |

## Debugging and evaluation

| Symbol | Purpose |
| ------ | ------- |
| `summarize_trace` | Payload-free span/interaction summary |
| `match_executions` | Align interactions across traces |
| `diff_traces` | Structural diff (`DiffReport`) |
| `debug_report` / `DebugReport` | Failure diagnostics |
| `run_evaluators` | Run offline evaluators |
| `EvaluationResult`, `EvaluationReport` | Eval outcomes |
| `EvaluationError` | Evaluation failures |

Built-in evaluators live under `agentreplay.evaluation` (e.g. `TraceSucceeded`,
`SpanExists`) and are not all re-exported at the package root.

## Testing / regression

| Symbol | Purpose |
| ------ | ------- |
| `load_trace_fixture` | Load golden JSON fixture |
| `run_regression_suite` | Offline fixture suite runner |
| `assert_status_ok`, `assert_span_present` | Common assertions |

Additional helpers (`save_trace_fixture`, more assertions, pytest fixtures) are
available from `agentreplay.testing`.

## Security

| Symbol | Purpose |
| ------ | ------- |
| `redact`, `RedactionPolicy` | Write-path redaction helpers |

## Exceptions

| Symbol | Purpose |
| ------ | ------- |
| `AgentReplayError` | Base error |
| `StorageError` | Persistence / fixture errors |
| `InstrumentationError` | Instrumentation misuse |

## Optional integrations

Framework adapters are **not** exported from the package root:

```python
from agentreplay.integrations.openai import instrument_openai
```

See [Integrations](integrations.md).

## Version

| Symbol | Purpose |
| ------ | ------- |
| `__version__` | Package version string |
