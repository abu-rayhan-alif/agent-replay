# CLI reference

Entrypoint: `agentreplay` (Typer).

```bash
agentreplay --help
agentreplay version
```

Shared storage options (most commands):

| Flag | Meaning |
| ---- | ------- |
| `--db PATH` | SQLite database path |
| `--path DIR` | Filesystem storage directory |
| `-v` / `--verbose` | INFO logging |

Commands exit nonzero on failure.

## list

```bash
agentreplay list [--status ok|error|unset] [--name-prefix NAME] [--limit N] [--json]
```

## inspect

```bash
agentreplay inspect TRACE_ID [--json]
```

## replay

```bash
agentreplay replay TRACE_ID [--allow-live]
```

Offline by default. `--allow-live` is an explicit opt-in and warns.

## diff / debug / eval

```bash
agentreplay diff LEFT_ID RIGHT_ID [--json]
agentreplay debug TRACE_ID [--json]
agentreplay eval TRACE_ID [--json]
```

Reports are payload-free (no request/response bodies).

## export / import

Portable schema-versioned JSON (never pickle).

```bash
# Export (redacts by default; refuse overwrite unless --force)
agentreplay export TRACE_ID -o trace.json
agentreplay export TRACE_ID -o trace.json --no-redact --force

# Import (refuse existing id unless --force; re-redact by default)
agentreplay import trace.json
agentreplay import trace.json --force --no-redact
```

Invalid schema versions, malformed JSON, and pickle payloads fail with a clear
error and exit code `1`.

## End-to-end workflow

```bash
# 1. Record via SDK, then list
agentreplay list --db .agentreplay/agentreplay.db

# 2. Inspect
agentreplay inspect <trace-id> --db .agentreplay/agentreplay.db

# 3. Export a fixture for regression
agentreplay export <trace-id> -o tests/fixtures/my-run.json --db .agentreplay/agentreplay.db

# 4. Diff / eval locally
agentreplay diff <a> <b> --db .agentreplay/agentreplay.db
agentreplay eval <trace-id> --db .agentreplay/agentreplay.db
```
