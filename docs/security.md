# Security

Security is a first-class concern for AgentReplay because agent traces can
contain prompts, tool outputs, credentials, and personal data.

## Principles

1. **Never store secrets in source code**
2. **Never commit `.env` files or credentials**
3. **Prefer safe serialization** (JSON / structured formats)
4. **Avoid `pickle` for trace data** (enforced by regression tests)
5. **Redact sensitive fields before persistence**
6. **Keep local databases out of version control**
7. **Minimize network use in the core library**
8. **Offline replay by default** (no silent live API fallback)

## Redaction

`agentreplay.security.redaction` masks sensitive values in nested dict/list
payloads before persistence. Defaults include common secret field names
(`api_key`, `authorization`, `password`, …) and pattern matches for bearer
tokens and key-like strings.

`AgentReplay.save_trace` applies the configured `RedactionPolicy` on the write
path. Disable only for local debugging; opting out emits a `UserWarning`.
Configure extras via `AGENTREPLAY_REDACTION_EXTRA_FIELDS` or
`AgentReplayConfig.redaction_extra_fields`.

Trace serialization uses JSON only. Do not introduce `pickle` for traces.

## Offline replay

`ReplaySession` defaults to offline mode (`allow_live=False`). Outbound socket
connects are blocked for the session lifetime, and wrapped tools /
`record_llm_call` return recorded responses instead of executing live side
effects. Opting into `allow_live=True` emits a `UserWarning` and is considered
dangerous.

Threat notes:

- Accidental live LLM/tool calls during replay can leak prompts and incur cost
- Untrusted pickle deserialization is an RCE risk — AgentReplay must not use it
- Inspect CLI/JSON output may still contain residual sensitive data if redaction
  was disabled; treat stored traces as sensitive

## Reporting vulnerabilities

See the repository [SECURITY.md](../SECURITY.md). Do not open public issues for
security vulnerabilities.

## CI and publishing

GitHub Actions workflows use least-privilege permissions. PyPI publishing is
configured for Trusted Publishing (OIDC) without hardcoded API tokens.
