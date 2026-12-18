"""Read a permitted web page. Never scrape Booking or Airbnb."""
from __future__ import annotations

import re

from olostep import Olostep

from ..cache import cached_call
from ..config import FETCH_TIMEOUT_S, OLOSTEP_API_KEY, reload_env
from ..schemas import ToolResult
from ..security import validate_public_http_url
from ..state import InvestigationState


def _live(url: str, max_chars: int) -> ToolResult:
    reload_env()
    from .. import config

    if not config.OLOSTEP_API_KEY:
        return ToolResult(ok=False, error="OLOSTEP_API_KEY is missing")
    client = Olostep(api_key=config.OLOSTEP_API_KEY)
    scraped = client.scrapes.create(
        url_to_scrape=url,
        formats=["markdown"],
        wait_before_scraping=2500,
    )
    markdown = getattr(scraped, "markdown_content", None) or ""
    metadata = getattr(scraped, "page_metadata", None) or {}
    title = ""
    if isinstance(metadata, dict):
        title = str(metadata.get("title") or metadata.get("ogTitle") or "")
    final_url = getattr(scraped, "url", None) or url
    # Drop inline base64 images so the excerpt keeps readable page text.
    cleaned = re.sub(r"!\[[^\]]*\]\(data:image/[^)]+\)", "", markdown)
    excerpt = cleaned[:max_chars]
    if not excerpt:
        return ToolResult(ok=False, error="blocked/unreachable", source_urls=[url])
    return ToolResult(
        ok=True,
        data={
            "title": title,
            "markdown_excerpt": excerpt,
            "final_url": final_url,
            "truncated": len(markdown) > max_chars,
        },
        source_urls=[url, str(final_url)],
    )


def fetch_page(state: InvestigationState, url: str, max_chars: int = 6000) -> dict:
    """Fetch a page as text/markdown. Returns ToolResult and never raises."""
    try:
        safe_url = validate_public_http_url(url, block_listing_sites=True)
        limit = max(500, min(int(max_chars or 6000), 12000))
        result = cached_call(
            "fetch_page",
            {"url": safe_url, "max_chars": limit},
            lambda: _live(safe_url, limit),
        )
        # Even a failed fetch of a public URL is a seen URL if the tool attempted it.
        state.add_seen([safe_url] + (result.get("source_urls") or []))
        return result
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
