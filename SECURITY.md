# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |
| < 0.1   | :x:                |

AgentReplay is in early development. Security fixes will be prioritized for the
latest published release on the `0.1.x` line once published.

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Preferred reporting methods:

1. Use [GitHub private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability) on this repository once enabled.
2. Contact the repository maintainers privately through the channel listed in the repository security settings.

Include as much detail as possible:

- Description of the issue
- Steps to reproduce
- Affected versions / commit
- Potential impact
- Suggested remediation (optional)

## Response Expectations

We aim to:

- Acknowledge reports within **7 days**
- Provide an initial assessment within **14 days**
- Coordinate a fix and disclosure timeline with the reporter when possible

Exact response times may vary while the project is in early development and
maintainer contact details are still being finalized.

## Security Design Principles

AgentReplay is designed with local-first, security-conscious defaults in mind:

- Do not store secrets in source code or example configs
- Prefer safe serialization formats (JSON); **never use `pickle` for traces**
- Redact sensitive fields on the write path before persistence (enabled by default)
- Keep local SQLite / trace databases outside version control
- Avoid unnecessary network requests in the core library
- Offline replay by default (`allow_live=False`); no silent live API fallback
- Prefer least-privilege defaults in CI and publishing workflows

Automated regressions in `tests/integration/test_security.py` assert the pickle
ban on storage/core modules and offline replay / redaction defaults. See also
`docs/security.md` and `docs/replay.md`.

## Scope Notes

Please report issues related to:

- Credential or secret leakage in recorded traces
- Unsafe deserialization
- Path traversal or local file abuse in storage backends
- Privilege escalation via CLI or configuration loading
- Supply-chain / dependency concerns that affect AgentReplay consumers

Out of scope for this policy (unless they create a security impact in AgentReplay itself):

- Vulnerabilities in third-party LLM providers or agent frameworks
- Issues that require unrealistic local machine access assumptions

Thank you for helping keep AgentReplay and its users safe.
