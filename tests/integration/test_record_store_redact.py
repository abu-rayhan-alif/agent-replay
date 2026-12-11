"""Cross-module integration: record → redact → persist → load (AR-023/103)."""

from __future__ import annotations

import warnings
from pathlib import Path

from agentreplay import AgentReplay, AgentReplayConfig, SpanKind
from agentreplay.storage.base import ListFilter


def test_client_persists_redacted_trace(tmp_path: Path) -> None:
    config = AgentReplayConfig(
        storage_dir=tmp_path / "data", sqlite_path=tmp_path / "t.db"
    )
    client = AgentReplay(config=config, storage_backend="sqlite")
    with client.trace("secure-run") as trace:
        with client.span(
            "llm", kind=SpanKind.LLM, input={"api_key": "sk-abcdefghijklmnop"}
        ):
            client.recorder.record_interaction(
                "chat",
                kind="llm",
                request={"Authorization": "Bearer super-secret-token"},
                response={"text": "ok"},
            )
    loaded = client.load_trace(trace.id)
    payload = loaded.to_dict()
    blob = str(payload)
    assert "super-secret-token" not in blob
    assert "sk-abcdefghijklmnop" not in blob
    assert client.list_traces(ListFilter(name_prefix="secure"))


def test_redaction_opt_out_warns_on_save(tmp_path: Path) -> None:
    config = AgentReplayConfig(
        storage_dir=tmp_path,
        sqlite_path=tmp_path / "x.db",
        redaction_enabled=False,
    )
    client = AgentReplay(config=config, storage_backend="memory")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with client.trace("plain") as trace:
            with client.span("s", input={"api_key": "sk-abcdefghijklmnop"}):
                pass
        assert any(issubclass(w.category, UserWarning) for w in caught)
    loaded = client.load_trace(trace.id)
    # Without redaction, secret may remain — documenting unsafe opt-out.
    assert "sk-abcdefghijklmnop" in str(loaded.to_dict())
