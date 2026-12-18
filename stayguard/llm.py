"""Thin wrapper around the xAI SDK client."""
from __future__ import annotations

import time
from typing import Any

from xai_sdk import Client

from . import config


def get_client() -> Any:
    """Return an xAI SDK client. Does not perform a network call by itself."""
    config.reload_env()
    if not config.XAI_API_KEY:
        raise RuntimeError("XAI_API_KEY is missing. Put a Grok API key in .env.")
    return Client(api_key=config.XAI_API_KEY)


def create_chat(*, tools: list | None = None, model: str | None = None) -> Any:
    """Create a chat session for intake, the tool loop, or a tool-less report call."""
    config.reload_env()
    client = get_client()
    kwargs: dict[str, Any] = {
        "model": model or config.MODEL,
        "reasoning_effort": "low",
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
        kwargs["include"] = ["inline_citations"]
    return client.chat.create(**kwargs)


def sample_with_retry(chat: Any, attempts: int = 3) -> Any:
    """Call the model, retrying twice after a short wait."""
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return chat.sample()
        except Exception as exc:  # network / API errors
            last_error = exc
            if attempt == attempts:
                break
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Grok call failed: {last_error}") from last_error


def parse_with_retry(chat: Any, shape: type, attempts: int = 3) -> tuple[Any, Any]:
    """Structured output with the same retry policy as sample()."""
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return chat.parse(shape)
        except Exception as exc:
            last_error = exc
            if attempt == attempts:
                break
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"Grok parse failed: {last_error}") from last_error
