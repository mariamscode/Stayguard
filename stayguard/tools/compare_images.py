"""Compare a listing image with a candidate match. Owner: B."""
from __future__ import annotations

from ..schemas import ToolResult
from ..state import InvestigationState


def compare_images(state: InvestigationState, image_id: str, candidate_image_url: str) -> dict:
    """Compare listing image_id with a candidate URL. Returns ToolResult and never raises."""
    try:
        raise NotImplementedError("tools.compare_images")
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
