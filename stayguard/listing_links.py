"""Classify links pasted in a listing. Platform pages are not opened."""
from __future__ import annotations

import re
from urllib.parse import urlparse

_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)

_PLATFORM_SUFFIXES = (
    "booking.com",
    "airbnb.com",
    "airbnb.at",
    "airbnb.co.uk",
    "vrbo.com",
    "expedia.com",
    "agoda.com",
    "tripadvisor.com",
    "tripadvisor.at",
    "tripadvisor.co.uk",
)

_PAYMENT_SUFFIXES = (
    "paypal.com",
    "paypal.me",
    "wise.com",
    "westernunion.com",
    "moneygram.com",
    "cash.app",
    "venmo.com",
    "revolut.me",
    "binance.com",
    "coinbase.com",
    "crypto.com",
    "paysafecard.com",
    "gifts.google.com",
)


def _host(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def _matches(host: str, suffixes: tuple[str, ...]) -> bool:
    return any(host == suffix or host.endswith("." + suffix) for suffix in suffixes)


def extract_urls(text: str) -> list[str]:
    found: list[str] = []
    for match in _URL.findall(text or ""):
        cleaned = match.rstrip(".,;")
        if cleaned not in found:
            found.append(cleaned)
    return found


def classify_url(url: str, property_url: str | None = None) -> str:
    """Return platform, payment, property, or other. Platform pages stay closed."""
    host = _host(url)
    if not host:
        return "other"
    property_host = _host(property_url or "")
    if property_host and (host == property_host or host.endswith("." + property_host)):
        return "property"
    if _matches(host, _PLATFORM_SUFFIXES):
        return "platform"
    if _matches(host, _PAYMENT_SUFFIXES):
        return "payment"
    return "other"


def payment_urls(text: str, property_url: str | None = None) -> list[str]:
    return [url for url in extract_urls(text) if classify_url(url, property_url) == "payment"]


def platform_urls(text: str) -> list[str]:
    return [url for url in extract_urls(text) if classify_url(url) == "platform"]


_SUBPAGE_HINTS = (
    "impressum",
    "imprint",
    "kontakt",
    "contact",
    "anfahrt",
    "adresse",
    "address",
    "standort",
    "location",
    "about",
    "ueber-uns",
    "ueber",
    "uber-uns",
    "legal",
)
_SKIP_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".svg", ".css", ".js", ".zip")


def subpage_urls(links: list[str], page_url: str, limit: int = 2) -> list[str]:
    """Pick a few same-site pages such as contact or imprint. Never another host."""
    base_host = _host(page_url)
    if not base_host:
        return []
    base_path = (urlparse(page_url).path or "/").rstrip("/").lower()
    ranked: list[tuple[int, str]] = []
    for raw in links or []:
        url = (raw or "").strip()
        host = _host(url)
        if host != base_host or urlparse(url).scheme.lower() not in {"http", "https"}:
            continue
        path = (urlparse(url).path or "/").lower()
        if path.rstrip("/") == base_path:
            continue
        if path.endswith(_SKIP_SUFFIXES):
            continue
        hint = next((index for index, word in enumerate(_SUBPAGE_HINTS) if word in path), None)
        if hint is None:
            continue
        ranked.append((hint, url.split("#", 1)[0]))
    ranked.sort(key=lambda item: item[0])
    chosen: list[str] = []
    for _, url in ranked:
        if url not in chosen:
            chosen.append(url)
        if len(chosen) >= limit:
            break
    return chosen
