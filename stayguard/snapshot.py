"""Read the snapshot the browser extension saved from the already open tab."""
from __future__ import annotations

import json
from pathlib import Path

from .photos import listing_photo_urls
from .security import static_block_reason


def prepare_snapshot(data: dict) -> dict:
    """Text and room photos from one open tab. A booking-platform URL is not fetched."""
    text = str(data.get("text") or "")[:12000]
    phone = " ".join(str(data.get("phone") or "").split())
    if phone and phone not in text:
        text = f"{text}\nPhone: {phone}".strip()
    url = str(data.get("url") or "").strip()
    blocked = static_block_reason(url) == "platform is blocked"
    return {
        "title": str(data.get("title") or ""),
        "text": text,
        "page_url": "" if blocked else url,
        "blocked_page": blocked,
        "image_urls": listing_photo_urls(list(data.get("image_urls") or []), limit=8),
    }


def load_snapshot(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return prepare_snapshot(data)
