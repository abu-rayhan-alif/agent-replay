# Evaluation

Deterministic, offline evaluation against recorded traces. No network and no
LLM-as-judge in core.

## Models

- `EvaluationResult` — one evaluator outcome (pass/fail, optional score)
- `EvaluationReport` — aggregate results with `schema_version`
- `AssertionOutcome` / `Score` — optional detail

## Runner

```python
from agentreplay import run_evaluators
from agentreplay.evaluation import TraceSucceeded, SpanExists, InteractionCount

report = run_evaluators(
    trace,
    [TraceSucceeded(), SpanExists("work"), InteractionCount(min_count=1)],
)
assert report.passed
```

## Built-ins

| Evaluator | Purpose |
| --------- | ------- |
| `TraceSucceeded` | Trace status is `ok` |
| `SpanExists` | Named span present |
| `MaxLatency` | Trace duration ≤ max ms |
| `InteractionCount` | Interaction count bounds |
| `AttributeEquals` | Trace/span attribute equals expected (secrets not echoed) |

## Custom evaluators

```python
from agentreplay.evaluation import register_evaluator, get_evaluator

class MyEval:
    name = "my_eval"
    def evaluate(self, trace):
        ...

register_evaluator(MyEval())
get_evaluator("my_eval")
```

## CLI

```bash
agentreplay eval <trace-id> -e trace_succeeded -e span_exists:work --json
agentreplay eval <trace-id> --output report.json
```

## Security

Evaluation reports omit request/response payloads. Prefer attribute key checks
over dumping prompt bodies.

## Pytest regression

See [Regression testing](regression.md) for fixtures, the pytest plugin, and
`run_regression_suite`.
