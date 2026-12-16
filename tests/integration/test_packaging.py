"""Packaging metadata and distribution smoke checks (AR-121)."""

from __future__ import annotations

import ast
import importlib.metadata
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_version_alignment() -> None:
    from agentreplay import __version__

    dist = importlib.metadata.version("agentreplay")
    assert __version__ == dist


def test_core_import_without_optional_vendors() -> None:
    """Ensure importing agentreplay does not pull openai/langchain."""
    code = (
        "import sys\n"
        "import agentreplay\n"
        "banned = {'openai', 'langchain', 'langchain_core'}\n"
        "hit = banned.intersection(sys.modules)\n"
        "assert not hit, hit\n"
        "print(agentreplay.__version__)\n"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        check=False,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_wheel_and_sdist_build(tmp_path: Path) -> None:
    out = tmp_path / "dist"
    completed = subprocess.run(
        [sys.executable, "-m", "build", "--outdir", str(out)],
        check=False,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if completed.returncode != 0 and "No module named build" in (
        completed.stdout + completed.stderr
    ):
        pytest.skip("build package not installed; install with pip install build")
    assert completed.returncode == 0, completed.stdout + completed.stderr
    wheels = list(out.glob("*.whl"))
    sdists = list(out.glob("*.tar.gz"))
    assert wheels, "expected a wheel"
    assert sdists, "expected an sdist"

    with zipfile.ZipFile(wheels[0]) as zf:
        names = zf.namelist()
        assert any(name.startswith("agentreplay/") for name in names)
        assert not any(name.startswith("ticket/") for name in names)
        assert any("integrations/openai" in name for name in names)

    with tarfile.open(sdists[0], "r:gz") as tf:
        members = [m.name for m in tf.getmembers()]
        assert any("pyproject.toml" in name for name in members)
        assert not any(
            "/ticket/" in name or name.endswith("/ticket") for name in members
        )


def test_integrations_are_lazy_in_source() -> None:
    path = ROOT / "src" / "agentreplay" / "integrations" / "openai.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    top_level_imports = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            top_level_imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            top_level_imports.append(node.module)
    assert "openai" not in top_level_imports
