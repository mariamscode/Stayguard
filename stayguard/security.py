"""Shared safety checks: SSRF, blocked hosts, uploads, forbidden verdict words."""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urlparse

from .config import BLOCKED_FETCH_HOSTS, MAX_UPLOAD_BYTES
from .schemas import FORBIDDEN_WORDS

_WORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(word) for word in FORBIDDEN_WORDS) + r")\b",
    re.IGNORECASE,
)


def contains_forbidden_words(text: str) -> bool:
    return bool(_WORD_RE.search(text or ""))


def redact_forbidden_words(text: str) -> str:
    """Keep the sentence readable, but never emit a verdict word."""
    return _WORD_RE.sub("[removed]", text or "")


def host_is_blocked(host: str) -> bool:
    hostname = (host or "").lower().rstrip(".")
    return any(hostname == blocked or hostname.endswith("." + blocked) for blocked in BLOCKED_FETCH_HOSTS)


def _is_private_ip(ip_text: str) -> bool:
    ip = ipaddress.ip_address(ip_text)
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_http_url(url: str, *, block_listing_sites: bool = True) -> str:
    """Allow only http(s) URLs that resolve to a public address.

    Raises ValueError with a short reason. Callers turn that into ToolResult.
    """
    raw = (url or "").strip()
    parsed = urlparse(raw)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("only http and https URLs are allowed")
    if not parsed.hostname:
        raise ValueError("URL has no host")
    if parsed.username or parsed.password:
        raise ValueError("URLs with credentials are not allowed")
    host = parsed.hostname
    if host_is_blocked(host) and block_listing_sites:
        raise ValueError("Booking and Airbnb pages are not fetched; paste the listing text instead")
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise ValueError(f"could not resolve host: {exc}") from exc
    for info in infos:
        ip_text = info[4][0]
        if _is_private_ip(ip_text):
            raise ValueError("URL resolves to a private or local address")
    return raw


def check_upload(filename: str, data: bytes) -> None:
    """Reject oversized or non-image uploads before they reach the agent."""
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(f"{filename} is larger than {MAX_UPLOAD_BYTES} bytes")
    if not data:
        raise ValueError(f"{filename} is empty")
    # JPEG / PNG / WEBP magic bytes. Screenshots are usually PNG or JPEG.
    if data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n") or data[0:4] == b"RIFF":
        return
    raise ValueError(f"{filename} is not a JPEG, PNG or WEBP image")
