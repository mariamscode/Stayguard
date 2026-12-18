"""OpenStreetMap Nominatim lookup. Max one request per 1.1 s, custom User-Agent."""
from __future__ import annotations

import threading
import time
from urllib.parse import urlencode

import requests

from .. import config
from ..cache import cached_call
from ..schemas import ToolResult
from ..security import assert_public_url
from ..state import InvestigationState

_LOCK = threading.Lock()
_LAST_CALL = 0.0


def nominatim_search_url(address: str) -> str:
    query = urlencode({"q": address, "format": "jsonv2", "limit": 3})
    return f"{config.NOMINATIM_URL}?{query}"


def _live(address: str) -> dict:
    global _LAST_CALL
    url = nominatim_search_url(address)
    blocked = assert_public_url(url)
    if blocked:
        return ToolResult(ok=False, error=blocked).model_dump()
    settings = config.get_settings()
    with _LOCK:
        wait = config.NOMINATIM_MIN_INTERVAL_S - (time.time() - _LAST_CALL)
        if wait > 0:
            time.sleep(wait)
        _LAST_CALL = time.time()
        response = requests.get(
            url,
            headers={"User-Agent": settings.user_agent, "Accept": "application/json"},
            timeout=config.TOOL_TIMEOUT_S,
        )
    if response.status_code >= 400:
        return ToolResult(ok=False, error=f"nominatim HTTP {response.status_code}", source_urls=[url]).model_dump()
    payload = response.json()
    if not isinstance(payload, list):
        return ToolResult(ok=False, error="nominatim returned an unexpected payload", source_urls=[url]).model_dump()
    results = []
    for row in payload[:3]:
        if not isinstance(row, dict):
            continue
        results.append(
            {
                "display_name": row.get("display_name") or "",
                "lat": float(row["lat"]) if row.get("lat") is not None else None,
                "lon": float(row["lon"]) if row.get("lon") is not None else None,
                "osm_type": row.get("osm_type") or "",
                "category": row.get("category") or row.get("class") or "",
                "type": row.get("type") or "",
            }
        )
    return ToolResult(
        ok=True,
        data={"results": results, "n": len(results), "query": address},
        source_urls=[url],
    ).model_dump()


def geocode_address(state: InvestigationState, address: str) -> dict:
    """Geocode an address. Replay reads cache and does not sleep or call Nominatim."""
    try:
        query = " ".join((address or "").split())
        if not query:
            return ToolResult(ok=False, error="address is empty").model_dump()
        result = cached_call("geocode_address", {"address": query}, lambda: _live(query))
        state.add_seen(result.get("source_urls") or [])
        return result
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
