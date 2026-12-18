"""Load a prepared test case or a captured page into ListingInput."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from .config import MAX_IMAGES, RUNS_DIR, TESTCASES_DIR
from .schemas import ListingInput
from .security import host_is_blocked

INBOX_PATH = RUNS_DIR / "inbox" / "latest.json"
MAX_PAGE_TEXT = 12000


def list_cases() -> list[str]:
    if not TESTCASES_DIR.exists():
        return []
    names = []
    for path in sorted(TESTCASES_DIR.iterdir()):
        if path.is_dir() and (path / "listing.txt").exists():
            names.append(path.name)
    return names


def load_case(case_id: str) -> ListingInput:
    folder = TESTCASES_DIR / case_id
    listing_path = folder / "listing.txt"
    if not listing_path.exists():
        raise FileNotFoundError(f"missing listing.txt for {case_id}")
    text = listing_path.read_text(encoding="utf-8")
    image_dir = folder / "images"
    image_paths = []
    if image_dir.exists():
        image_paths = [
            str(p)
            for p in sorted(image_dir.iterdir())
            if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ][:MAX_IMAGES]
    image_urls: list[str] = []
    urls_path = folder / "image_urls.txt"
    if urls_path.exists():
        for line in urls_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                image_urls.append(line)
        image_urls = image_urls[:MAX_IMAGES]
    optional_url = None
    url_path = folder / "optional_url.txt"
    if url_path.exists():
        optional_url = url_path.read_text(encoding="utf-8").strip() or None
    return ListingInput(
        text=text,
        image_paths=image_paths,
        image_urls=image_urls,
        optional_url=optional_url,
        case_id=case_id,
    )


def case_dir(case_id: str) -> Path:
    return TESTCASES_DIR / case_id


def _http_url(value: str) -> str | None:
    raw = (value or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return raw
    return None


def load_inbox() -> dict | None:
    """Return the last page the extension saved, or None."""
    if not INBOX_PATH.exists():
        return None
    try:
        data = json.loads(INBOX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def listing_from_page(snapshot: dict) -> ListingInput:
    """Turn a captured browser page into the agent's ListingInput.

    The phone number is part of the text because the frozen schema has no phone field.
    Booking and Airbnb URLs stay out of optional_url so the server does not fetch them.
    """
    page_url = _http_url(str(snapshot.get("page_url") or ""))
    title = str(snapshot.get("title") or "").strip()
    body = str(snapshot.get("text") or "").strip()[:MAX_PAGE_TEXT]
    phone = str(snapshot.get("phone") or "").strip()
    image_urls: list[str] = []
    for raw in snapshot.get("image_urls") or []:
        url = _http_url(str(raw))
        if url and url not in image_urls:
            image_urls.append(url)
        if len(image_urls) >= MAX_IMAGES:
            break

    lines = []
    if title:
        lines.append(title)
    if phone:
        lines.append(f"Phone: {phone}")
    if page_url:
        lines.append(f"Page: {page_url}")
    if body:
        lines.append(body)
    text = "\n".join(lines).strip()
    if not text:
        raise ValueError("captured page has no text")

    optional_url = None
    if page_url:
        host = urlparse(page_url).hostname or ""
        if not host_is_blocked(host):
            optional_url = page_url

    return ListingInput(
        text=text,
        image_paths=[],
        image_urls=image_urls,
        optional_url=optional_url,
        case_id=None,
    )
