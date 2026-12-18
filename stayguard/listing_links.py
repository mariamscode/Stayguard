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
