# Configuration

AgentReplay is configured through a typed, local-first settings object
(`AgentReplayConfig`) and optional `AGENTREPLAY_*` environment variables.

Configuration loading never performs network requests and must not store
secrets. Prefer environment variables or untracked local files for credentials
used by *your* agent code — not AgentReplay config fields.

## Defaults (safe)

| Setting | Default | Meaning |
|---------|---------|---------|
| Storage directory | `.agentreplay/` | Local data root |
| SQLite path | `.agentreplay/agentreplay.db` | Default DB under storage dir |
| Redaction | **enabled** | Mask sensitive values before persistence |
| Live replay | **disabled** | Offline replay by default |
| Log level | `WARNING` | Library logging verbosity |

## Environment variables

Prefix: `AGENTREPLAY_`

| Variable | Type | Description |
|----------|------|-------------|
| `AGENTREPLAY_STORAGE_DIR` | path | Local storage directory |
| `AGENTREPLAY_SQLITE_PATH` | path | Explicit SQLite database file |
| `AGENTREPLAY_REDACTION_ENABLED` | bool | `true`/`false`/`1`/`0`/`yes`/`no`/`on`/`off` |
| `AGENTREPLAY_REDACTION_EXTRA_FIELDS` | csv | Extra field names to redact (comma-separated) |
| `AGENTREPLAY_ALLOW_LIVE_REPLAY` | bool | Allow live external calls during replay (**dangerous**; default off) |
| `AGENTREPLAY_LOG_LEVEL` | string | `CRITICAL`, `ERROR`, `WARNING`, `INFO`, `DEBUG`, or `NOTSET` |

## Python usage

```python
from agentreplay.config import AgentReplayConfig

# Safe defaults
config = AgentReplayConfig.defaults()

# From environment
config = AgentReplayConfig.from_env()

# Explicit values
config = AgentReplayConfig(
    storage_dir=".agentreplay",
    redaction_enabled=True,
    allow_live_replay=False,
    log_level="WARNING",
)

# Diagnostics without secrets
print(config.safe_dict())
```

Invalid values raise `ConfigError` (also available as `agentreplay.ConfigError`).
It is part of the public `AgentReplayError` hierarchy and remains a
`ValueError` subclass for compatibility.

## Logging

AgentReplay uses the standard-library logger namespace `agentreplay`.
`AGENTREPLAY_LOG_LEVEL` / `AgentReplayConfig.log_level` control that logger.

- Default level is `WARNING` (quiet).
- Payload helpers log **summaries only** (keys/lengths), never raw values.
- Payload summaries are emitted at **DEBUG** only, and only when the config
  log level enables debug.

Library internals import `agentreplay.logging_utils` (not part of the public
`__all__` surface).

## Notes

- `.agentreplay/`, `*.db`, and `.env` are gitignored by the project template.
- `AgentReplay` and storage backends consume `AgentReplayConfig` for paths and
  redaction policy (`build_redaction_policy()`).
- Keeping `ALLOW_LIVE_REPLAY` false is required for reproducible, cost-safe replay.
