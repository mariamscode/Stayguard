"""Per-run investigation state. Owner: A."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse, urlunparse

from .schemas import Evidence, ListingFacts


def normalize_url(url: str) -> str:
    """Normalize URLs for provenance checks: strip, lowercase host, drop trailing slash."""
    raw = url.strip()
    parsed = urlparse(raw)
    if not parsed.scheme or not parsed.netloc:
        return raw.rstrip("/")
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), host, path, "", parsed.query, ""))


@dataclass
class InvestigationState:
    facts: ListingFacts | None = None
    images: dict[str, str] = field(default_factory=dict)  # image_id -> local path
    image_urls: dict[str, str] = field(default_factory=dict)  # image_id -> public URL
    ledger: list[Evidence] = field(default_factory=list)
    seen_urls: set[str] = field(default_factory=set)
    tool_log: list[dict] = field(default_factory=list)
    step: int = 0
    started_at: float = field(default_factory=time.time)
    cost_usd: float = 0.0
    tool_calls: int = 0
    cache_mode: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def add_seen(self, urls: list[str]) -> None:
        self.seen_urls.update(normalize_url(u) for u in urls if u)

    def next_evidence_id(self) -> str:
        return f"ev_{len(self.ledger) + 1}"
