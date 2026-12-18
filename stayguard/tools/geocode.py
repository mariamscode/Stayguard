"""OpenStreetMap Nominatim lookup.

Policy: max 1 request/second and a custom User-Agent. Returns ToolResult and never raises.
"""
from __future__ import annotations

import re
import threading
import time

import requests

from ..cache import cached_call
from ..config import NOMINATIM_URL, TOOL_TIMEOUT_S, USER_AGENT
from ..schemas import ToolResult
from ..state import InvestigationState

_LOCK = threading.Lock()
_LAST_CALL = 0.0


def _wait_for_rate_limit() -> None:
    global _LAST_CALL
    with _LOCK:
        wait = 1.1 - (time.time() - _LAST_CALL)
        if wait > 0:
            time.sleep(wait)
        _LAST_CALL = time.time()


def fallback_queries(address: str) -> list[str]:
    """Nominatim misses some Austrian forms such as 'A-1010'. Retry a cleaned query."""
    queries = [address]
    stripped = re.sub(r"\bA-(\d{4})\b", r"\1", address).strip()
    if stripped and stripped not in queries:
        queries.append(stripped)
    return queries


def _search(address: str) -> list[dict]:
    _wait_for_rate_limit()
    response = requests.get(
        NOMINATIM_URL,
        params={"q": address, "format": "json", "limit": 3, "addressdetails": 0},
        headers={"User-Agent": USER_AGENT},
        timeout=TOOL_TIMEOUT_S,
    )
    response.raise_for_status()
    return response.json(), response.url


def _live(address: str) -> ToolResult:
    rows = []
    used_query = address
    search_url = ""
    for query in fallback_queries(address):
        rows, search_url = _search(query)
        used_query = query
        if rows:
            break
    results = []
    source_urls = []
    for row in rows[:3]:
        osm_type = row.get("osm_type")
        osm_id = row.get("osm_id")
        page = ""
        if osm_type and osm_id:
            page = f"https://www.openstreetmap.org/{osm_type}/{osm_id}"
            source_urls.append(page)
        results.append(
            {
                "display_name": row.get("display_name"),
                "lat": row.get("lat"),
                "lon": row.get("lon"),
                "osm_type": osm_type,
                "category": row.get("class"),
                "type": row.get("type"),
                "osm_url": page,
            }
        )
    # The search URL itself is also a source the agent may cite.
    if search_url:
        source_urls.append(search_url)
    return ToolResult(
        ok=True,
        data={"query": used_query, "n": len(results), "results": results},
        source_urls=source_urls,
    )


def geocode_address(state: InvestigationState, address: str | None = None, query: str | None = None) -> dict:
    """Geocode an address or 'name, city' via Nominatim. `query` is accepted as an alias."""
    try:
        text = (address or query or "").strip()
        if not text:
            return ToolResult(ok=False, error="address is required").model_dump()
        result = cached_call("geocode_address", {"address": text}, lambda: _live(text))
        state.add_seen(result.get("source_urls") or [])
        return result
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
