# Architecture

AgentReplay is designed as a **modular monolith**: one installable Python
package with clear internal boundaries, optimized for local-first workflows.

## Design goals

- Framework-independent core
- Local-first storage and inspection
- Minimal runtime dependencies (`typer` only by default)
- Explicit security and redaction hooks
- Optional framework adapters via extras (never imported by core)

## Package layout

```text
agentreplay/
  core/             # traces, spans, recorder, context
  instrumentation/  # decorators, tool wrappers, LLM helper
  replay/           # offline replay session, catalog, matching, guard
  debugging/        # inspect, match, diff, debug reports
  evaluation/       # evaluators, runner, export
  testing/          # fixtures, assertions, pytest plugin, suite runner
  storage/          # persistence abstractions + JSON serialize
  security/         # redaction
  integrations/     # optional adapters (openai, …); lazy vendor imports
  cli/              # Typer CLI
```

## Public SDK surface

Supported imports are listed in `agentreplay.__all__`. See [API](api.md).
Framework adapters are imported from `agentreplay.integrations.*` only.

### Exception hierarchy

```text
AgentReplayError
├── ConfigError (also ValueError)
├── StorageError
├── ReplayError
├── EvaluationError
└── InstrumentationError
```

### Shared core types

- `Status` — `unset` / `ok` / `error` (aliases: `TraceStatus`, `SpanStatus`)
- `SpanKind` — `llm` / `tool` / `retrieval` / `chain` / `custom`
- `Event` — timed event (alias: `SpanEvent`)
- Schema versioning: [Schema](schema.md)

### Interaction records

`InteractionRecord` captures external request/response pairs (tool/LLM/HTTP)
with a stable `match_key` for replay. Supports `redacted` / `redaction_markers`.

## Core concepts

### Trace / Span / Recorder / Context

A **trace** is one agent run; **spans** nest work units; the **recorder** owns
lifecycle; **contextvars** propagate the active trace/span (task-local under
`asyncio`).

### Concurrency limits (honest)

- **Supported:** one `Recorder` per asyncio task or thread; contextvars keep
  traces isolated across tasks/threads when each uses its own recorder.
- **Unsupported:** sharing a single `Recorder` across overlapping concurrent
  traces (nested or parallel). The recorder raises `AgentReplayError` when a
  second trace is started while one is active.
- **Unsupported:** nested `ReplaySession` contexts in the same task.

### Storage

Backends: SQLite (default), filesystem JSON, in-memory. Serialization is JSON
only — never pickle.

### Replay

`ReplaySession` is offline-by-default with a fail-closed network guard. Duplicate
`match_key` values are consumed FIFO unless configured to error.

### Testing

Golden fixtures, assertions, pytest plugin, and `run_regression_suite` reuse
diff/eval engines without duplicating logic.

### Integrations

Optional extras (`openai`, planned `langchain`) keep heavy SDKs out of the
default install. See [Integrations](integrations.md).

## Related ADRs

See `ticket/DECISIONS.md` (local planning) for ADR-001 onward — especially
local-first, no pickle, offline replay, payload-free diagnostics, and explicit
golden updates.
