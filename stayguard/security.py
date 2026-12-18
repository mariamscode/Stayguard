"""Provenance, upload, SSRF, and wording guards. Tools call these before I/O."""
from __future__ import annotations

import ipaddress
import re
import socket
from pathlib import Path
from urllib.parse import urljoin, urlparse

from .schemas import FORBIDDEN_WORDS

# The frozen schema tuple stays as-is. German accusation words are filtered here too.
EXTRA_FORBIDDEN_WORDS = (
    "betrug",
    "betrüger",
    "betrueger",
    "gefälscht",
    "gefaelscht",
    "gestohlen",
    "scammer",
    "fraudulent",
)

BLOCKED_HOST_SUFFIXES = (
    "booking.com",
    "airbnb.com",
    "airbnb.at",
    "airbnb.co.uk",
    "vrbo.com",
    "expedia.com",
    "expedia.at",
    "agoda.com",
    "tripadvisor.com",
    "tripadvisor.at",
    "tripadvisor.co.uk",
)

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def forbidden_words() -> tuple[str, ...]:
    return tuple(dict.fromkeys((*FORBIDDEN_WORDS, *EXTRA_FORBIDDEN_WORDS)))


def sanitize_text(text: str) -> str:
    """Replace accusation words. Matching is case-insensitive and whole-word."""
    cleaned = text or ""
    for word in forbidden_words():
        cleaned = re.sub(rf"\b{re.escape(word)}\b", "risk indicator", cleaned, flags=re.IGNORECASE)
    return cleaned


def contains_forbidden(text: str) -> bool:
    blob = text or ""
    return any(re.search(rf"\b{re.escape(word)}\b", blob, flags=re.IGNORECASE) for word in forbidden_words())


def wrap_untrusted(text: str) -> str:
    body = text or ""
    if "<UNTRUSTED_DATA>" in body and "</UNTRUSTED_DATA>" in body:
        return body
    return f"<UNTRUSTED_DATA>\n{body}\n</UNTRUSTED_DATA>"


def unwrap_untrusted(text: str) -> str:
    return (text or "").replace("<UNTRUSTED_DATA>", "").replace("</UNTRUSTED_DATA>", "").strip()


def sanitize_filename(name: str) -> str:
    base = Path(name or "upload").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "upload"


def _store_upload(filename: str, data: bytes, suffix: str) -> Path:
    from . import config

    config.RUNS_DIR.mkdir(parents=True, exist_ok=True)
    cleaned = sanitize_filename(filename)
    if not cleaned.lower().endswith(suffix):
        cleaned = f"{Path(cleaned).stem}{suffix}"
    dest = config.RUNS_DIR / cleaned
    if dest.exists():
        dest = config.RUNS_DIR / f"{dest.stem}_{len(data)}{dest.suffix}"
    dest.write_bytes(data)
    return dest


def extract_pdf_text(path: Path, max_pages: int = 12, max_chars: int = 40000) -> str:
    """Read text from a PDF. Returns an empty string when the file has none."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        parts: list[str] = []
        for page in list(reader.pages)[:max_pages]:
            parts.append(page.extract_text() or "")
        return "\n".join(parts)[:max_chars].strip()
    except Exception:
        return ""


def extract_pdf_images(path: Path, limit: int = 2) -> list[Path]:
    """Save up to `limit` real photos embedded in a PDF. Skips icons. Never raises."""
    saved: list[Path] = []
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
    except Exception:
        return []
    for page in list(reader.pages)[:12]:
        try:
            images = list(page.images)
        except Exception:
            continue
        for image in images:
            if len(saved) >= limit:
                return saved
            data = getattr(image, "data", b"") or b""
            if len(data) < 20_000 or len(data) > MAX_UPLOAD_BYTES:
                continue
            try:
                saved.append(save_upload(getattr(image, "name", None) or "listing-photo.jpg", data))
            except ValueError:
                continue
    return saved


def save_upload(filename: str, data: bytes) -> Path:
    """Store a JPEG, PNG, WebP, or PDF upload under runs/. Rejects other bytes."""
    from io import BytesIO

    from PIL import Image, UnidentifiedImageError

    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("file is larger than 25 MiB")
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf" or data.startswith(b"%PDF-"):
        if not data.startswith(b"%PDF-"):
            raise ValueError("file is not a PDF")
        return _store_upload(filename or "listing.pdf", data, ".pdf")
    try:
        with Image.open(BytesIO(data)) as probe:
            probe.verify()
        with Image.open(BytesIO(data)) as image:
            kind = image.format
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("file must be a JPEG, PNG, WebP, or PDF") from exc
    if kind not in ALLOWED_IMAGE_FORMATS:
        raise ValueError("file must be a JPEG, PNG, WebP, or PDF")
    ext = { "JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp" }[kind]
    stored_name = filename or f"upload{ext}"
    if Path(stored_name).suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
        stored_name = f"{Path(stored_name).stem}{ext}"
    return _store_upload(stored_name, data, Path(stored_name).suffix.lower())


def _host_blocked(host: str) -> bool:
    host = host.lower().rstrip(".")
    return any(host == suffix or host.endswith("." + suffix) for suffix in BLOCKED_HOST_SUFFIXES)


def _ip_not_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or not ip.is_global
    )


def static_block_reason(url: str) -> str | None:
    """Reject dangerous URLs without DNS. Safe to call on the replay path."""
    raw = (url or "").strip()
    if not raw:
        return "empty url"
    if re.match(r"^(javascript|file|data|vbscript):", raw, flags=re.IGNORECASE):
        return "blocked url scheme"
    parsed = urlparse(raw)
    if parsed.scheme.lower() not in {"http", "https"}:
        return "only http and https urls are allowed"
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return "missing host"
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        return "localhost is blocked"
    if _host_blocked(host):
        return "platform is blocked"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return None
    if _ip_not_public(ip):
        return "private or link-local address is blocked"
    return None


def assert_public_url(url: str) -> str | None:
    """Like static_block_reason, and also reject hostnames that resolve privately."""
    reason = static_block_reason(url)
    if reason:
        return reason
    host = urlparse(url).hostname or ""
    try:
        ipaddress.ip_address(host)
        return None
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return f"could not resolve host {host}"
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if _ip_not_public(ip):
            return "host resolves to a private or link-local address"
    return None


def iter_redirect_targets(response_url: str, location: str) -> str:
    return urljoin(response_url, location)


def redact_secrets(text: str) -> str:
    """Strip credential-shaped strings before a payload is written to cache/."""
    cleaned = text or ""
    patterns = (
        r"xai-[A-Za-z0-9_\-]{8,}",
        r"apify_api_[A-Za-z0-9]{8,}",
        r"(?i)bearer\s+[A-Za-z0-9._\-]{8,}",
        r"(?i)(api[_-]?key|token|authorization)\s*[:=]\s*\S+",
    )
    for pattern in patterns:
        cleaned = re.sub(pattern, "[redacted]", cleaned)
    return cleaned


def redact_payload(value):
    if isinstance(value, str):
        return redact_secrets(value)
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    if isinstance(value, dict):
        return {key: redact_payload(item) for key, item in value.items()}
    return value
