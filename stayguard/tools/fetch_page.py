"""Read a permitted public page. Booking, Airbnb and private hosts are refused."""
from __future__ import annotations

import re

import requests

from .. import config
from ..cache import cached_call
from ..schemas import ToolResult
from ..security import assert_public_url, static_block_reason, wrap_untrusted
from ..state import InvestigationState, normalize_url


_HREF = re.compile(r"""href\s*=\s*["']([^"'#]+)["']""", re.IGNORECASE)
_MD_LINK = re.compile(r"\[[^\]]+\]\((https?://[^)\s]+)\)", re.IGNORECASE)


def _html_links(raw: str, base: str) -> list[str]:
    from urllib.parse import urljoin

    found: list[str] = []
    for href in _HREF.findall(raw or ""):
        target = href.strip()
        if not target or target.lower().startswith(("mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base, target).split("#", 1)[0]
        if absolute not in found:
            found.append(absolute)
    return found


def _html_to_text(raw: str) -> str:
    import re

    text = re.sub(r"(?is)<script.*?>.*?</script>", " ", raw)
    text = re.sub(r"(?is)<style.*?>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _live(url: str, max_chars: int) -> dict:
    settings = config.get_settings()
    current = url
    response = None
    for _ in range(5):
        blocked = assert_public_url(current)
        if blocked:
            return ToolResult(ok=False, error=blocked, source_urls=[current]).model_dump()
        response = requests.get(
            current,
            headers={"User-Agent": settings.user_agent, "Accept": "text/html,application/json;q=0.8,*/*;q=0.5"},
            timeout=config.TOOL_TIMEOUT_S,
            allow_redirects=False,
        )
        if response.status_code in {301, 302, 303, 307, 308}:
            location = response.headers.get("Location")
            if not location:
                break
            from urllib.parse import urljoin

            current = urljoin(current, location)
            continue
        break
    else:
        return ToolResult(ok=False, error="too many redirects", source_urls=[current]).model_dump()
    if response is None:
        return ToolResult(ok=False, error="no response").model_dump()
    final_url = str(response.url or current)
    if response.status_code >= 400:
        return ToolResult(
            ok=False,
            error=f"HTTP {response.status_code}",
            source_urls=[final_url],
        ).model_dump()
    body = response.text or ""
    links = _html_links(body, final_url)
    content_type = response.headers.get("Content-Type", "")
    if "html" in content_type or body.lstrip().startswith("<"):
        body = _html_to_text(body)
    excerpt = wrap_untrusted(body[:max_chars])
    return ToolResult(
        ok=True,
        data={
            "title": "",
            "markdown_excerpt": excerpt,
            "final_url": normalize_url(final_url),
            "links": links,
        },
        source_urls=[normalize_url(final_url)],
    ).model_dump()


def _olostep(url: str, max_chars: int) -> dict | None:
    settings = config.get_settings()
    if not settings.olostep_api_key:
        return None
    try:
        from olostep import Olostep

        result = Olostep(api_key=settings.olostep_api_key).scrapes.create(
            url_to_scrape=url,
            formats=["markdown"],
            links_on_page={"absolute_links": True},
        )
        markdown = getattr(result, "markdown_content", None) or ""
        if not markdown:
            return None
        links = list(getattr(result, "links_on_page", None) or [])
        if not links:
            links = _MD_LINK.findall(markdown)
        final = normalize_url(url)
        return ToolResult(
            ok=True,
            data={
                "title": "",
                "markdown_excerpt": wrap_untrusted(markdown[:max_chars]),
                "final_url": final,
                "links": links,
            },
            source_urls=[final],
        ).model_dump()
    except Exception:
        return None


def fetch_page(state: InvestigationState, url: str, max_chars: int = 6000) -> dict:
    """Fetch markdown for a public page. Never raises."""
    try:
        blocked = static_block_reason(url)
        if blocked:
            return ToolResult(ok=False, error=blocked).model_dump()
        normalized = normalize_url(url)
        limit = max(500, min(int(max_chars or 6000), 20000))

        def live() -> dict:
            scraped = _olostep(normalized, limit)
            if scraped and scraped.get("ok"):
                return scraped
            return _live(normalized, limit)

        result = cached_call("fetch_page", {"url": normalized, "max_chars": limit}, live)
        state.add_seen(result.get("source_urls") or [])
        return result
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
