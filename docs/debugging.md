# Debugging and diff

Library helpers for inspecting and comparing recorded executions without
exposing sensitive payloads.

## Inspect

```python
from agentreplay import summarize_trace
from agentreplay.debugging import span_tree, error_spans, span_path

summary = summarize_trace(trace)
errors = error_spans(trace)
tree = span_tree(trace)
```

## Match and diff

```python
from agentreplay import diff_traces, match_executions

match = match_executions(baseline, candidate)
report = diff_traces(baseline, candidate)  # ignores ids/timestamps by default
```

Diffs compare statuses, span names/kinds/safe attributes, and interaction
`match_key` alignment. Request/response bodies are never included.

## Failure report

```python
from agentreplay import debug_report

report = debug_report(trace=trace)  # and/or replay=ReplayResult(...)
```

## CLI

```bash
agentreplay diff <baseline-id> <candidate-id> --db path/to.db
agentreplay debug <trace-id> --db path/to.db --json
```
