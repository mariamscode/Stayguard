"""Record and replay tool results. Replay mode must stay clearly labeled. Owner: B."""
from __future__ import annotations

from collections.abc import Callable

from .schemas import ToolResult


def cache_key(tool_name: str, args: dict) -> str:
    """Stable hash key for one tool call."""
    raise NotImplementedError("cache.cache_key")


def cached_call(tool_name: str, args: dict, live_fn: Callable[[], ToolResult]) -> dict:
    """Return a live ToolResult dict, or a labeled replay result when cache mode is on."""
    raise NotImplementedError("cache.cached_call")
