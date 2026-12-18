"""OpenStreetMap Nominatim lookup. Owner: B.

Policy: max 1 request/second and a custom User-Agent. Returns ToolResult and never raises.
"""
from __future__ import annotations

from ..schemas import ToolResult
from ..state import InvestigationState


def geocode_address(state: InvestigationState, address: str) -> dict:
    """Geocode an address or 'name, city' via Nominatim."""
    try:
        raise NotImplementedError("tools.geocode_address")
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
