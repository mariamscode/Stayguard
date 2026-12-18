"""Thin wrapper around the xAI SDK. Importing this module does not call the network."""
from __future__ import annotations

from typing import Any

from .config import get_settings
from .tools import TOOLS


def get_client() -> Any:
    """Return an xAI SDK client. Raises if XAI_API_KEY is missing."""
    settings = get_settings()
    if not settings.xai_api_key:
        raise RuntimeError("XAI_API_KEY is not set")
    from xai_sdk import Client

    return Client(api_key=settings.xai_api_key)


def create_chat(*, tools: list | None = None, model: str | None = None, include_search: bool = True) -> Any:
    """Create a chat for intake, the tool loop, or a tool-less report call."""
    settings = get_settings()
    if not settings.xai_api_key:
        raise RuntimeError("XAI_API_KEY is not set")
    from xai_sdk.chat import tool as sdk_tool

    client = get_client()
    sdk_tools: list[Any] = []
    if include_search:
        from xai_sdk.tools import web_search, x_search

        sdk_tools.extend([web_search(), x_search()])
    for spec in tools if tools is not None else TOOLS:
        sdk_tools.append(
            sdk_tool(
                name=spec["name"],
                description=spec["description"],
                parameters=spec["parameters"],
            )
        )
    kwargs: dict[str, Any] = {"model": model or settings.model}
    if sdk_tools:
        kwargs["tools"] = sdk_tools
    return client.chat.create(**kwargs)
