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


_STREET_WORD = r"[A-ZÄÖÜa-zäöüß][\wÄÖÜäöüß.\-]*"
_STREET = re.compile(
    rf"\b((?:{_STREET_WORD}\s+){{0,2}}{_STREET_WORD}"
    rf"(?:straße|strasse|gasse|weg|ring|allee|ufer|kai|street|road|avenue|lane)"
    rf"\s+\d{{1,4}}[a-zA-Z]?"
    rf"|{_STREET_WORD}(?:\s+{_STREET_WORD}){{0,2}}\s+(?:platz|square)\s+\d{{1,4}}[a-zA-Z]?)\b",
    re.IGNORECASE,
)
_LEADING_PLACE = re.compile(
    r"^(?:österreich|austria|deutschland|germany|schweiz|switzerland|"
    r"wien|vienna|salzburg|graz|linz|berlin|münchen|muenchen|munich|zürich|zurich)\s+",
    re.IGNORECASE,
)
_NIGHT_PRICE = re.compile(
    r"(?:€|eur)\s*(\d{2,4}(?:[.,]\d{2})?)\s*(?:/|pro\s*)?(?:nacht|night)|"
    r"(\d{2,4}(?:[.,]\d{2})?)\s*(?:€|eur)\s*(?:/|pro\s*)?(?:nacht|night)",
    re.IGNORECASE,
)
_HOSTED = re.compile(
    r"(?:hosted by|gastgeber(?:in)?|angeboten von)\s*[:\-]?\s+"
    r"([A-ZÄÖÜ][\w'’\-]+(?:\s+[A-ZÄÖÜ][\w'’\-]+){0,2})",
    re.IGNORECASE,
)
_TITLE_SKIP = re.compile(
    r"^(?:guest favorite|gäste-favorit|gaeste-favorit|superhost|show all photos|"
    r"entire (?:rental unit|home|place)|gesamte unterkunft|private room|"
    r"where you.?ll be|wo du sein wirst)$",
    re.IGNORECASE,
)
_TITLE_KIND = re.compile(
    r"\b(?:apartment|loft|wohnung|studio|home|room|zimmer|suite|house|haus|flat)\b.+\bin\b",
    re.IGNORECASE,
)
_PLACES = {
    "wien": ("Wien", "Austria"),
    "vienna": ("Wien", "Austria"),
    "salzburg": ("Salzburg", "Austria"),
    "graz": ("Graz", "Austria"),
    "linz": ("Linz", "Austria"),
    "innsbruck": ("Innsbruck", "Austria"),
    "berlin": ("Berlin", "Germany"),
    "münchen": ("München", "Germany"),
    "muenchen": ("München", "Germany"),
    "munich": ("München", "Germany"),
    "zürich": ("Zürich", "Switzerland"),
    "zurich": ("Zürich", "Switzerland"),
    "hamburg": ("Hamburg", "Germany"),
}


def _street(text: str) -> str | None:
    match = _STREET.search(text or "")
    if not match:
        return None
    value = " ".join(match.group(1).split())
    trimmed = value
    while True:
        nxt = _LEADING_PLACE.sub("", trimmed)
        if nxt == trimmed:
            break
        trimmed = nxt
    return trimmed or value


def _place(text: str) -> tuple[str | None, str | None]:
    for match in re.finditer(r"[A-Za-zÄÖÜäöüß]{3,}", text or ""):
        found = _PLACES.get(match.group(0).lower())
        if found:
            return found
    country = None
    if re.search(r"\bösterreich\b|\baustria\b", text or "", re.IGNORECASE):
        country = "Austria"
    elif re.search(r"\bdeutschland\b|\bgermany\b", text or "", re.IGNORECASE):
        country = "Germany"
    elif re.search(r"\bschweiz\b|\bswitzerland\b", text or "", re.IGNORECASE):
        country = "Switzerland"
    return None, country


def _title(text: str) -> str | None:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    for index, line in enumerate(lines[:30]):
        if not re.search(r"guest favorite|gäste-favorit|gaeste-favorit", line, re.IGNORECASE):
            continue
        for candidate in lines[index + 1 : index + 5]:
            if _usable_title(candidate):
                return candidate
    for line in lines[:20]:
        if _TITLE_KIND.search(line) and _usable_title(line):
            return line
    return None


def _usable_title(line: str) -> bool:
    if not 8 <= len(line) <= 90:
        return False
    if line.startswith(("€", "http", "Name:", "Address:", "Price:")):
        return False
    if _TITLE_SKIP.match(line) or re.match(r"^\d", line):
        return False
    return "·" not in line and "•" not in line


def _fill_from_prose(facts: ListingFacts, text: str) -> ListingFacts:
    """Fill empty labeled fields from ordinary listing prose. Never overwrites a label."""
    data = facts.model_dump()
    if not data.get("name"):
        data["name"] = _title(text)
    if not data.get("address"):
        street = _street(text or "")
        if street:
            data["address"] = street
    city, country = _place(text or "")
    if not data.get("city") and city:
        data["city"] = city
    if not data.get("country") and country:
        data["country"] = country
    if data.get("price_per_night") is None:
        price = _NIGHT_PRICE.search(text or "")
        if price:
            raw = price.group(1) or price.group(2)
            data["price_per_night"] = float(raw.replace(",", "."))
            data["currency"] = data.get("currency") or "EUR"
    if not data.get("host_name"):
        host = _HOSTED.search(text or "")
        if host:
            data["host_name"] = host.group(1).strip()
    return ListingFacts(**data)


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
    facts = ListingFacts(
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
    return _fill_from_prose(facts, text)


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
