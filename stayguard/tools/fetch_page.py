"""Read a permitted web page. Owner: B. Never scrape Booking or Airbnb."""
from __future__ import annotations

from ..schemas import ToolResult
from ..state import InvestigationState


def fetch_page(state: InvestigationState, url: str, max_chars: int = 6000) -> dict:
    """Fetch a page as text/markdown. Returns ToolResult and never raises."""
    try:
        raise NotImplementedError("tools.fetch_page")
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
