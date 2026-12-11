"""Optional LangChain callback adapter (AR-113).

Minimal, experimental support for record-mode capture via a callback handler.
Requires ``pip install 'agentreplay[langchain]'`` for real LangChain runtimes;
unit tests and the example use duck-typed fakes so core CI stays vendor-free.

The handler is intentionally duck-typed (does not subclass BaseCallbackHandler)
so mypy/core imports never require ``langchain_core``. LangChain accepts callback
objects that implement the relevant ``on_*`` methods.
"""

from __future__ import annotations

from contextlib import suppress
from typing import Any
from uuid import UUID

from agentreplay.exceptions import InstrumentationError
from agentreplay.instrumentation.llm import record_llm_call
from agentreplay.integrations._optional import require_module
from agentreplay.integrations.base import AdapterInfo

__all__ = [
    "LANGCHAIN_ADAPTER_INFO",
    "AgentReplayCallbackHandler",
    "LangChainAdapter",
    "require_langchain",
]

LANGCHAIN_ADAPTER_INFO = AdapterInfo(
    name="langchain",
    extra="langchain",
    package="langchain-core",
    status="experimental",
    notes=(
        "Minimal callback handler for LLM start/end in record mode. "
        "Not a full LangChain runtime integration; streaming and complex "
        "chains are untested. Prefer instrument()/wrap_tool for production."
    ),
)


def require_langchain() -> Any:
    """Import ``langchain_core`` or raise a clear install error."""
    return require_module("langchain_core", extra="langchain", package="langchain-core")


class AgentReplayCallbackHandler:
    """Record LangChain-style LLM callbacks into the active AgentReplay trace.

    Supported (best-effort):
    - ``on_llm_start`` / ``on_llm_end`` (and chat model equivalents)

    Unsupported / untested:
    - streaming tokens
    - async callback variants beyond sync methods
    - tool/retriever graphs end-to-end
    """

    info = LANGCHAIN_ADAPTER_INFO

    def __init__(self, *, name: str = "langchain.llm") -> None:
        self.name = name.strip() or "langchain.llm"
        self._pending: dict[str, dict[str, Any]] = {}

    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        del parent_run_id, tags
        key = str(run_id)
        model = None
        if isinstance(serialized, dict):
            model = serialized.get("id") or serialized.get("name")
        if isinstance(metadata, dict):
            model = metadata.get("ls_model_name") or metadata.get("model") or model
        self._pending[key] = {
            "prompts": list(prompts),
            "model": model if isinstance(model, str) else None,
            "kwargs": {k: v for k, v in kwargs.items() if k != "invocation_params"},
        }

    def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[Any],
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        prompts: list[str] = []
        for message in messages:
            if isinstance(message, list):
                prompts.append(repr(message))
            else:
                content = getattr(message, "content", None)
                prompts.append(content if isinstance(content, str) else repr(message))
        self.on_llm_start(
            serialized,
            prompts,
            run_id=run_id,
            parent_run_id=parent_run_id,
            tags=tags,
            metadata=metadata,
            **kwargs,
        )

    def on_llm_end(
        self,
        response: Any,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> Any:
        del parent_run_id, kwargs
        key = str(run_id)
        pending = self._pending.pop(key, {})
        generations = getattr(response, "generations", None)
        text_out: Any
        if generations:
            flat: list[str] = []
            for block in generations:
                for gen in block:
                    text = getattr(gen, "text", None)
                    if text is None and hasattr(gen, "message"):
                        text = getattr(gen.message, "content", None)
                    flat.append(text if isinstance(text, str) else repr(gen))
            text_out = flat if len(flat) != 1 else flat[0]
        else:
            text_out = getattr(response, "content", response)

        request = {
            "prompts": pending.get("prompts", []),
            "model": pending.get("model"),
        }
        with suppress(InstrumentationError):
            return record_llm_call(
                name=self.name,
                request=request,
                response={"content": text_out},
                model=pending.get("model"),
            )
        # No active trace — callback is a no-op outside AgentReplay contexts.
        return None

    def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        del parent_run_id, kwargs, error
        self._pending.pop(str(run_id), None)


class LangChainAdapter:
    """Adapter facade returning a callback handler instance."""

    info = LANGCHAIN_ADAPTER_INFO

    def instrument(self, target: Any = None, /, *args: Any, **kwargs: Any) -> Any:
        del args
        name = str(kwargs.get("name", "langchain.llm"))
        if target is not None and not isinstance(target, AgentReplayCallbackHandler):
            raise InstrumentationError(
                "LangChainAdapter.instrument returns a new callback handler; "
                "pass it to LangChain via callbacks=[handler]. "
                f"Received unexpected target type {type(target).__name__}."
            )
        return AgentReplayCallbackHandler(name=name)
