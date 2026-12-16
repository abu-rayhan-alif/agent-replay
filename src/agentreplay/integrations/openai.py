"""Optional OpenAI SDK instrumentation adapter (AR-112)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from agentreplay.exceptions import InstrumentationError
from agentreplay.instrumentation.llm import record_llm_call
from agentreplay.integrations._optional import require_module
from agentreplay.integrations.base import AdapterInfo

__all__ = [
    "OPENAI_ADAPTER_INFO",
    "OpenAIAdapter",
    "instrument_openai",
    "require_openai",
]

OPENAI_ADAPTER_INFO = AdapterInfo(
    name="openai",
    extra="openai",
    package="openai",
    status="experimental",
    notes=(
        "Wraps chat.completions.create (sync). Uses record_llm_call for "
        "record/replay. No live network in unit tests; redact on persist."
    ),
)


def require_openai() -> Any:
    """Import the ``openai`` package or raise a clear install error."""
    return require_module("openai", extra="openai", package="openai")


class OpenAIAdapter:
    """Adapter that instruments an OpenAI client instance."""

    info = OPENAI_ADAPTER_INFO

    def instrument(
        self,
        target: Any,
        /,
        *args: Any,
        name: str = "openai.chat.completions",
        **kwargs: Any,
    ) -> Any:
        del args, kwargs
        return instrument_openai(target, name=name)


def instrument_openai(
    client: Any,
    *,
    name: str = "openai.chat.completions",
) -> Any:
    """Instrument ``client.chat.completions.create`` for record/replay.

    Returns the same client instance after wrapping. Requires the optional
    ``openai`` extra only when you want type compatibility with the real SDK;
    the wrapper operates on duck-typed attributes and works with test doubles.
    """
    if client is None:
        raise InstrumentationError("instrument_openai requires a client instance.")

    try:
        completions = client.chat.completions
    except AttributeError as exc:
        raise InstrumentationError(
            "OpenAI client must expose chat.completions for instrumentation."
        ) from exc

    original = getattr(completions, "create", None)
    if not callable(original):
        raise InstrumentationError(
            "OpenAI client.chat.completions.create is missing or not callable."
        )
    if getattr(original, "__agentreplay_instrumented__", False):
        return client

    wrapped = _wrap_create(original, name=name)
    wrapped.__agentreplay_instrumented__ = True  # type: ignore[attr-defined]
    completions.create = wrapped
    return client


def _wrap_create(
    original: Callable[..., Any],
    *,
    name: str,
) -> Callable[..., Any]:
    def create(*args: Any, **kwargs: Any) -> Any:
        request = _normalize_request(args, kwargs)
        model = request.get("model")
        model_name = model if isinstance(model, str) else None

        # Replay path: return recorded response without calling the live client.
        from agentreplay.replay.session import get_active_replay_session

        if get_active_replay_session() is not None:
            return record_llm_call(
                name=name,
                request=request,
                response=None,
                model=model_name,
            )

        response = original(*args, **kwargs)
        record_llm_call(
            name=name,
            request=request,
            response=_serialize_response(response),
            model=model_name,
            usage=_extract_usage(response),
        )
        return response

    return create


def _normalize_request(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    payload: dict[str, Any] = dict(kwargs)
    if args:
        # OpenAI create is keyword-oriented; stash positional args safely.
        payload["_args"] = list(args)
    # Avoid persisting raw api_key if callers stuffed it into kwargs.
    for key in list(payload):
        if key.lower() in {"api_key", "authorization", "token"}:
            payload[key] = "***"
    return payload


def _extract_usage(response: Any) -> Mapping[str, Any] | None:
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    if isinstance(usage, Mapping):
        return dict(usage)
    data: dict[str, Any] = {}
    for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = getattr(usage, field, None)
        if value is not None:
            data[field] = value
    return data or None


def _serialize_response(response: Any) -> Any:
    """Convert SDK objects into JSON-friendly structures for storage."""
    if response is None or isinstance(response, str | int | float | bool | dict | list):
        return response
    model_dump = getattr(response, "model_dump", None)
    if callable(model_dump):
        try:
            return model_dump()
        except Exception:  # pragma: no cover - defensive
            pass
    to_dict = getattr(response, "to_dict", None)
    if callable(to_dict):
        try:
            return to_dict()
        except Exception:  # pragma: no cover - defensive
            pass
    # Fallback: capture common chat completion attributes.
    choices = getattr(response, "choices", None)
    if choices is not None:
        serialized_choices = []
        for choice in choices:
            message = getattr(choice, "message", None)
            serialized_choices.append(
                {
                    "index": getattr(choice, "index", None),
                    "message": {
                        "role": getattr(message, "role", None),
                        "content": getattr(message, "content", None),
                    }
                    if message is not None
                    else None,
                    "finish_reason": getattr(choice, "finish_reason", None),
                }
            )
        return {
            "id": getattr(response, "id", None),
            "model": getattr(response, "model", None),
            "choices": serialized_choices,
            "usage": _extract_usage(response),
        }
    return {"type": type(response).__name__, "repr": repr(response)[:200]}
