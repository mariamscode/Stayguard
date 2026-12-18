"""Choose listing photos. Award marks and logos are not room photos."""
from __future__ import annotations

# Keep this list in step with extension/content.js.
_SKIP_WORDS = (
    "sprite",
    "icon",
    "logo",
    "pixel",
    "tracking",
    "badge",
    "michelin",
    "award",
    "best-hotels",
    "best_hotels",
    "best-hotel",
)


def is_listing_photo_url(url: str) -> bool:
    """True for an http(s) photo that is not a seal, logo, or tracking pixel."""
    raw = (url or "").strip()
    lowered = raw.lower()
    if not lowered.startswith(("http://", "https://")):
        return False
    path = lowered.split("?", 1)[0]
    if path.endswith(".svg") or lowered.startswith("data:"):
        return False
    return not any(word in lowered for word in _SKIP_WORDS)


def listing_photo_urls(urls: list[str], limit: int = 8) -> list[str]:
    """Keep page order and drop seals. The agent still checks at most two."""
    kept: list[str] = []
    seen: set[str] = set()
    for url in urls or []:
        if not is_listing_photo_url(url) or url in seen:
            continue
        seen.add(url)
        kept.append(url)
        if len(kept) >= limit:
            break
    return kept
