"""Thin wrapper around the xAI SDK client. Owner: A."""
from __future__ import annotations

from typing import Any


def get_client() -> Any:
    """Return an xAI SDK client. Does not perform a network call by itself."""
    raise NotImplementedError("llm.get_client")


def create_chat(*, tools: list | None = None, model: str | None = None) -> Any:
    """Create a chat session for intake, the tool loop, or a tool-less report call."""
    raise NotImplementedError("llm.create_chat")
