"""Record and replay tool results. Replay hits are always marked cached=True."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

from . import config
from .schemas import ToolResult
from .security import redact_payload


def cache_key(tool_name: str, args: dict) -> str:
    """Stable hash for one tool call. Callers must pass JSON-friendly args."""
    payload = json.dumps(
        {"tool": tool_name, "args": args},
        sort_keys=True,
        ensure_ascii=True,
        default=str,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def cache_path(tool_name: str, args: dict) -> Path:
    return config.CACHE_DIR / tool_name / f"{cache_key(tool_name, args)}.json"


def cached_call(tool_name: str, args: dict, live_fn: Callable[[], dict]) -> dict:
    """Return a ToolResult dict. Replay never calls live_fn."""
    path = cache_path(tool_name, args)
    if config.replay():
        if not path.exists():
            return ToolResult(
                ok=False,
                error=f"replay cache miss for {tool_name}",
                cached=True,
            ).model_dump()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return ToolResult(ok=False, error=f"replay cache read failed: {exc}", cached=True).model_dump()
        if not isinstance(data, dict):
            return ToolResult(ok=False, error="replay cache was not an object", cached=True).model_dump()
        data["cached"] = True
        return data

    try:
        result = live_fn()
        if not isinstance(result, dict):
            result = ToolResult(ok=False, error="tool returned a non-dict").model_dump()
    except Exception as exc:  # noqa: BLE001 — tools must not raise to the agent
        result = ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
    result["cached"] = False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(redact_payload(result), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass
    return result
