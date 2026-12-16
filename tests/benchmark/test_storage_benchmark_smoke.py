"""Optional benchmark smoke (AR-140). Excluded from default pytest via -m 'not benchmark'."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.benchmark

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "benchmark_storage.py"


def _load_benchmark_module():
    spec = importlib.util.spec_from_file_location(
        "agentreplay_benchmark_storage", _SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_benchmark_smoke_runs_quickly() -> None:
    module = _load_benchmark_module()
    rows = module.run_benchmark(spans=40, interactions=40, repeats=1)
    labels = {row["label"] for row in rows}
    assert "sqlite_save" in labels
    assert "filesystem_load" in labels
    assert all(row["median_ms"] >= 0 for row in rows)
