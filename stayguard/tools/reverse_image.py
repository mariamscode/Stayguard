"""Reverse image search. Owner: B.

Uses the frozen contract: image_id, not a raw path. Returns ToolResult and never raises.
"""
from __future__ import annotations

from ..schemas import ToolResult
from ..state import InvestigationState


def reverse_image_search(state: InvestigationState, image_id: str) -> dict:
    """Find public pages that contain this listing image."""
    try:
        raise NotImplementedError("tools.reverse_image_search")
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
