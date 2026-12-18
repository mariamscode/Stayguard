"""Parse listing text without a model. Used in replay and as the live fallback."""
from __future__ import annotations

import math
import re

from .schemas import ListingFacts

_FIELD = re.compile(r"^([A-Za-z][A-Za-z ]{1,40}):\s*(.+)$", re.MULTILINE)
_PROXIMITY = re.compile(
    r"(\d+)\s*(?:min|mins|minutes|minuten)\s*(?:zu|zum|zur|to|from|vom|von)?\s+"
    r"([A-Za-zÄÖÜäöüß][\wÄÖÜäöüß\-]+)",
    re.IGNORECASE,
)
_STOP_TOKENS = {
    "hotel",
    "apartment",
    "wohnung",
    "vienna",
    "wien",
    "residenz",
    "suite",
    "guesthouse",
    "pension",
    "zimmer",
    "loft",
    "room",
    "house",
    "home",
    "flat",
}


def _fields(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for match in _FIELD.finditer(text or ""):
        found[match.group(1).strip().lower()] = match.group(2).strip()
    return found


def parse_listing_text(text: str) -> ListingFacts:
    fields = _fields(text)
    price = None
    currency = None
    raw_price = fields.get("price")
    if raw_price:
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*([A-Za-z]{3})?", raw_price)
        if match:
            price = float(match.group(1).replace(",", "."))
            currency = (match.group(2) or fields.get("currency") or "").upper() or None
    claims = [match.group(1).strip() for match in re.finditer(r"^Claim:\s*(.+)$", text or "", re.MULTILINE)]
    for minutes, landmark in proximity_claims(text):
        claims.append(f"{minutes} min to {landmark}")
    # Preserve order while dropping duplicates.
    deduped: list[str] = []
    for claim in claims:
        if claim not in deduped:
            deduped.append(claim)
    return ListingFacts(
        name=fields.get("name"),
        address=fields.get("address"),
        city=fields.get("city"),
        country=fields.get("country"),
        price_per_night=price,
        currency=currency,
        host_name=fields.get("host"),
        contact=fields.get("contact"),
        payment_terms=fields.get("payment"),
        claims=deduped,
    )


def address_query(facts: ListingFacts | None) -> str | None:
    if facts is None or not facts.address:
        return None
    parts = [facts.address.strip()]
    if facts.city and facts.city.lower() not in facts.address.lower():
        parts.append(facts.city.strip())
    if facts.country and facts.country.lower() not in facts.address.lower():
        parts.append(facts.country.strip())
    return ", ".join(part for part in parts if part)


def proximity_claims(text: str) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    seen: set[str] = set()
    for match in _PROXIMITY.finditer(text or ""):
        landmark = match.group(2).strip(" .,;")
        key = landmark.lower()
        if key in seen:
            continue
        seen.add(key)
        found.append((int(match.group(1)), landmark))
    return found


def distinctive_tokens(name: str | None) -> set[str]:
    tokens = re.findall(r"[a-zäöü]{5,}", (name or "").lower())
    return {token for token in tokens if token not in _STOP_TOKENS}


def name_in_text(name: str | None, text: str | None) -> bool:
    tokens = distinctive_tokens(name)
    if not tokens:
        return False
    blob = (text or "").lower()
    return any(token in blob for token in tokens)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))
