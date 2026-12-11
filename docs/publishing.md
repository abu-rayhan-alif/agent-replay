# Publishing (maintainers)

AgentReplay publishes to PyPI with **Trusted Publishing (OIDC)**. There are no
long-lived PyPI API tokens in GitHub secrets.

## Workflow

- File: `.github/workflows/publish.yml`
- Triggers:
  - Push of a tag matching `v*` → CI → build → publish
  - `workflow_dispatch` with `dry_run=true` (default) → build + twine check only

## One-time PyPI trusted publisher setup

1. Create the PyPI project `agentreplay` (manual, once).
2. In PyPI → Publishing → Trusted publishers → Add GitHub:
   - Owner: `abu-rayhan-alif`
   - Repository: `agent-replay`
   - Workflow: `publish.yml`
   - Environment: `pypi`
3. In GitHub → Settings → Environments → create `pypi` (optional protection rules).
4. Confirm `.github/workflows/publish.yml` has `permissions.id-token: write` on the
   publish job.

Do **not** store PyPI passwords or API tokens in the repository.

## Dry-run build

From GitHub Actions → Publish → Run workflow → leave dry_run enabled.

Locally:

```bash
python -m pip install build twine
python -m build
twine check dist/*
```

## Release gate

Tagging and publishing still require **explicit maintainer approval**. See
[Versioning](versioning.md).
