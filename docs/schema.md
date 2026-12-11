# Schema versioning

Persisted AgentReplay documents include a `schema_version` integer.

## Current policy

| Constant | Value |
|----------|-------|
| Current writer version | `1` |
| Supported reader versions | `{1}` |

- Writers always emit the current schema version.
- Readers call `validate_schema_version()` before accepting a document.
- Unsupported or malformed versions raise **`StorageError`** (not a silent upgrade).
- There is no automatic migration yet; future versions will add explicit migrations.

## Compatibility rules

1. Additive, backward-compatible changes may remain on version `1` only when older
   readers can ignore unknown fields safely.
2. Breaking changes require bumping `schema_version` and expanding
   `SUPPORTED_SCHEMA_VERSIONS` with a tested migration path.
3. Trace, interaction, and future storage backends share this policy.

## Python API

```python
from agentreplay import SCHEMA_VERSION, validate_schema_version
from agentreplay.exceptions import StorageError

assert SCHEMA_VERSION == 1
validate_schema_version(1)  # ok

try:
    validate_schema_version(99)
except StorageError:
    ...
```
