# Contributing (Docs)

This page summarizes how to contribute. The full guide lives in
[CONTRIBUTING.md](../CONTRIBUTING.md) at the repository root.

## Quick setup

```bash
pip install -e ".[dev]"
pre-commit install
ruff check src tests
mypy src tests
pytest
```

## Documentation contributions

- Prefer clear, accurate language over marketing claims
- Distinguish **implemented** vs **planned** features
- Keep examples minimal and secret-free
- Update MkDocs pages under `docs/` and the root README when needed

## Local docs preview

```bash
mkdocs serve
```

## Code of Conduct

All contributors must follow the [Code of Conduct](../CODE_OF_CONDUCT.md).
