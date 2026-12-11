# Example: Basic recording

Records a short agent-style run with a wrapped local tool, persists to SQLite,
and prints CLI commands to inspect the trace.

## Run

```bash
# from repository root after: pip install -e .
python examples/basic_recording/main.py
```

Then:

```bash
agentreplay list --db examples/basic_recording/.agentreplay-example/example.db
agentreplay inspect <trace-id> --db examples/basic_recording/.agentreplay-example/example.db
```

## Notes

- No API keys or network calls
- Example DB path is local under `.agentreplay-example/` (gitignored patterns cover `*.db`)
