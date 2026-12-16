#!/usr/bin/env python3
"""Local storage / replay / diff benchmarks (AR-140).

Not part of default CI (avoid flaky timing gates). Run manually:

    python scripts/benchmark_storage.py
    python scripts/benchmark_storage.py --spans 500 --interactions 500

Prints wall-clock timings for SQLite and filesystem backends plus replay/diff.
"""

from __future__ import annotations

import argparse
import statistics
import time
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory

from agentreplay.core.recorder import Recorder
from agentreplay.debugging import diff_traces
from agentreplay.replay import ReplaySession
from agentreplay.storage.filesystem import FilesystemStorage
from agentreplay.storage.sqlite import SQLiteStorage


def _build_trace(*, spans: int, interactions: int, name: str = "bench"):
    recorder = Recorder()
    with recorder.trace(name) as trace:
        for index in range(spans):
            with recorder.span(f"span-{index}"):
                if index < interactions:
                    recorder.record_interaction(
                        f"tool-{index % 50}",
                        kind="tool",
                        request={"args": [], "kwargs": {"i": index}},
                        response={"ok": True, "i": index},
                    )
    return trace


def _timed(label: str, fn, *, repeats: int = 3) -> dict[str, float]:
    samples: list[float] = []
    peak_kib = 0.0
    for _ in range(repeats):
        tracemalloc.start()
        started = time.perf_counter()
        fn()
        elapsed = time.perf_counter() - started
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        samples.append(elapsed * 1000.0)
        peak_kib = max(peak_kib, peak / 1024.0)
    return {
        "label": label,
        "median_ms": statistics.median(samples),
        "min_ms": min(samples),
        "max_ms": max(samples),
        "peak_kib": peak_kib,
    }


def run_benchmark(
    *, spans: int, interactions: int, repeats: int
) -> list[dict[str, float]]:
    results: list[dict[str, float]] = []
    with TemporaryDirectory(prefix="agentreplay-bench-") as tmp:
        root = Path(tmp)
        sqlite = SQLiteStorage(root / "bench.db")
        fs = FilesystemStorage(root / "fs")

        def save_sqlite() -> None:
            sqlite.save_trace(_build_trace(spans=spans, interactions=interactions))

        results.append(_timed("sqlite_save", save_sqlite, repeats=repeats))

        trace = _build_trace(spans=spans, interactions=interactions, name="load-target")
        sqlite.save_trace(trace)
        trace_id = trace.id

        def load_sqlite() -> None:
            sqlite.load_trace(trace_id)

        results.append(_timed("sqlite_load", load_sqlite, repeats=repeats))

        def save_fs() -> None:
            fs.save_trace(
                _build_trace(spans=spans, interactions=interactions, name="fs-save")
            )

        results.append(_timed("filesystem_save", save_fs, repeats=repeats))

        fs_trace = _build_trace(
            spans=spans, interactions=interactions, name="fs-load-target"
        )
        fs.save_trace(fs_trace)

        def load_fs() -> None:
            fs.load_trace(fs_trace.id)

        results.append(_timed("filesystem_load", load_fs, repeats=repeats))

        loaded = sqlite.load_trace(trace_id)

        def replay() -> None:
            with ReplaySession.from_trace(loaded):
                pass

        results.append(_timed("replay_session", replay, repeats=repeats))

        left = _build_trace(spans=min(spans, 200), interactions=min(interactions, 200))
        right = _build_trace(spans=min(spans, 200), interactions=min(interactions, 200))

        def compare() -> None:
            diff_traces(left, right)

        results.append(_timed("diff_traces", compare, repeats=repeats))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spans", type=int, default=300)
    parser.add_argument("--interactions", type=int, default=300)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print(
        f"AgentReplay storage benchmark "
        f"(spans={args.spans}, interactions={args.interactions}, repeats={args.repeats})"
    )
    rows = run_benchmark(
        spans=args.spans, interactions=args.interactions, repeats=args.repeats
    )
    print(
        f"{'op':<18} {'median_ms':>10} {'min_ms':>10} {'max_ms':>10} {'peak_KiB':>10}"
    )
    for row in rows:
        print(
            f"{row['label']:<18} {row['median_ms']:10.2f} {row['min_ms']:10.2f} "
            f"{row['max_ms']:10.2f} {row['peak_kib']:10.1f}"
        )


if __name__ == "__main__":
    main()
