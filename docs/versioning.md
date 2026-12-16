# Versioning and changelog process

AgentReplay follows [Semantic Versioning](https://semver.org/) and
[Keep a Changelog](https://keepachangelog.com/).

## Single source of truth

1. Package version in `pyproject.toml` (`[project].version`)
2. Runtime version in `src/agentreplay/__init__.py` (`__version__`)
3. Git tags: `vMAJOR.MINOR.PATCH` (for example `v0.1.0`)

These three must match for every public release.

## Changelog discipline

- User-facing changes land under `## [Unreleased]` in `CHANGELOG.md`
- Private scratch notes may live in local `ticket/CHANGELOG_NOTES.md` (gitignored)
- On release: move Unreleased notes into a dated version section, then tag

## Release checklist (maintainers)

1. Deps for the milestone are DONE in the backlog
2. `pytest`, `ruff`, and `mypy` are green locally
3. `__version__` and `pyproject.toml` version bumped together
4. `CHANGELOG.md` updated
5. CI green on `main`
6. Tag `vX.Y.Z` only with explicit approval to publish
7. PyPI publish via Trusted Publishing workflow (OIDC) — no long-lived tokens

Do not tag or publish without explicit maintainer approval.

Maintainer setup for OIDC / dry-run builds: [Publishing](publishing.md).
