"""Record and replay tool results. Replay mode must stay clearly labeled."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from .config import CACHE_DIR, current_mode
from .schemas import ToolResult


def cache_key(tool_name: str, args: dict) -> str:
    """Stable hash key for one tool call."""
    payload = json.dumps({"tool": tool_name, "args": args}, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def _path(tool_name: str, key: str) -> Path:
    folder = CACHE_DIR / tool_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{key}.json"


def cached_call(tool_name: str, args: dict, live_fn: Callable[[], ToolResult]) -> dict:
    """Return a live ToolResult dict, or a labeled replay result when cache mode is on."""
    key = cache_key(tool_name, args)
    path = _path(tool_name, key)
    mode = current_mode()

    if mode == "replay":
        if not path.exists():
            return ToolResult(
                ok=False,
                error=f"replay cache miss for {tool_name}",
                cached=True,
            ).model_dump()
        stored = json.loads(path.read_text(encoding="utf-8"))
        stored["cached"] = True
        return stored

    result = live_fn()
    dumped = result.model_dump()
    dumped["cached"] = False
    # Keep successful answers for replay. A failed call must not freeze a bad demo result.
    if dumped.get("ok"):
        path.write_text(json.dumps(dumped, indent=2, ensure_ascii=False), encoding="utf-8")
    return dumped
