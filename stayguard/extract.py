"""Literal fact extraction. Nothing is guessed. Missing values stay None."""
from __future__ import annotations

import re
from urllib.parse import urlparse

_UI_PATTERNS = (
    re.compile(r"guest favou?rites?", re.IGNORECASE),
    re.compile(r"gäste-favorit|gaeste-favorit", re.IGNORECASE),
    re.compile(r"rare find", re.IGNORECASE),
    re.compile(r"seltener fund", re.IGNORECASE),
    re.compile(r"superhost", re.IGNORECASE),
    re.compile(r"identity verified", re.IGNORECASE),
    re.compile(r"identität bestätigt|identitaet bestaetigt", re.IGNORECASE),
    re.compile(r"you won'?t be charged yet", re.IGNORECASE),
    re.compile(r"heute (?:wird )?nichts (?:fällig|faellig|belastet)", re.IGNORECASE),
    re.compile(r"only \d+ left", re.IGNORECASE),
    re.compile(r"nur noch \d+ (?:übrig|uebrig)", re.IGNORECASE),
    re.compile(r"to protect your payment[^\n.]{0,120}", re.IGNORECASE),
    re.compile(r"never transfer money[^\n.]{0,80}", re.IGNORECASE),
)
_SAFETY_SENTENCE = re.compile(
    r"[^\n.]*(?:to protect your payment|never transfer money|never pay outside|communicate outside of)[^\n.]*",
    re.IGNORECASE,
)
_REVIEW = re.compile(
    r"(?P<rating>\d(?:[.,]\d{1,2}))\s*(?:[·•|/]|out of\s*5|von\s*5)?\s*"
    r"(?P<count>\d{1,3}(?:[.,]\d{3})*|\d+)\s*"
    r"(?P<word>reviews?|bewertungen|bewertung)",
    re.IGNORECASE,
)
_STREET = re.compile(
    r"\b([A-ZÄÖÜa-zäöüß][\wÄÖÜäöüß.\-]*(?:straße|strasse|gasse|weg|ring|allee|street|road|avenue)"
    r"\s+\d{1,4}[a-zA-Z]?)\b",
    re.IGNORECASE,
)
_PLATZ = re.compile(
    r"\b([A-ZÄÖÜa-zäöüß][\wÄÖÜäöüß.\-]*(?:\s+[A-ZÄÖÜa-zäöüß][\wÄÖÜäöüß.\-]*){0,2}\s+"
    r"(?:platz|square)\s+\d{1,4}[a-zA-Z]?)\b",
    re.IGNORECASE,
)
_LABELED = re.compile(r"^(name|address|city|country|price|host|contact|payment)\s*:\s*(.+)$", re.IGNORECASE | re.MULTILINE)
_HOSTED = re.compile(
    r"(?:hosted by|gastgeber(?:in)?|angeboten von)\s*[:\-]?\s+([A-ZÄÖÜ][\w'’\-]+(?:\s+[A-ZÄÖÜ][\w'’\-]+){0,2})",
    re.IGNORECASE,
)
_YEARS = re.compile(r"(\d+)\s+years? hosting|seit\s+(\d+)\s+Jahren", re.IGNORECASE)
_NIGHT = re.compile(
    r"(?:€|eur|\$|usd|gbp|£)\s*(\d{2,5}(?:[.,]\d{2})?)\s*(?:/|pro\s*)?(?:nacht|night)|"
    r"(\d{2,5}(?:[.,]\d{2})?)\s*(?:€|eur|usd|gbp|£)\s*(?:/|pro\s*)?(?:nacht|night)",
    re.IGNORECASE,
)
_PHONE = re.compile(r"\+\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_WU = re.compile(r"western union", re.IGNORECASE)
_CRYPTO = re.compile(r"bitcoin|crypto(?:currency)?|krypto", re.IGNORECASE)
_GIFT = re.compile(r"gift card|geschenkkarte", re.IGNORECASE)
_PAYPAL = re.compile(r"paypal(?:\.me|\s+friends)?", re.IGNORECASE)
_BANK = re.compile(r"bank transfer|wire transfer|überweisung|ueberweisung", re.IGNORECASE)
_PLATFORM_PAY = re.compile(
    r"pay (?:with|through|via)\s+(?:airbnb|booking(?:\.com)?)|zahlung über\s+(?:airbnb|booking)",
    re.IGNORECASE,
)
_NOT_CHARGED = re.compile(
    r"you won'?t be charged yet|heute (?:wird )?nichts (?:fällig|faellig|belastet)|"
    r"nothing due today|du musst noch nichts bezahlen",
    re.IGNORECASE,
)
_DEADLINE = re.compile(
    r"today only|heute noch|within \d+\s*hours?|innerhalb von \d+\s*stunden|"
    r"100\s*%\s*(?:up[\s-]*front|in advance|im voraus)",
    re.IGNORECASE,
)
_OFF_CONTACT = re.compile(
    r"(?:only|nur|ausschlie[sß]lich).{0,24}(?:whatsapp|telegram)|"
    r"whatsapp only|nur (?:per |über |ueber )?whatsapp|"
    r"contact me (?:on|via)\s+(?:whatsapp|telegram)",
    re.IGNORECASE,
)
_CANCEL = re.compile(
    r"free cancellation[^\n.]{0,60}|kostenlose stornierung[^\n.]{0,60}",
    re.IGNORECASE,
)
_DATE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Januar|Februar|März|Maerz|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)"
    r"\s+20\d{2}\b",
    re.IGNORECASE,
)
_CITIES = {
    "wien": "Wien",
    "vienna": "Wien",
    "salzburg": "Salzburg",
    "graz": "Graz",
    "linz": "Linz",
    "innsbruck": "Innsbruck",
    "berlin": "Berlin",
    "münchen": "München",
    "muenchen": "München",
    "munich": "München",
    "hamburg": "Hamburg",
    "prague": "Prague",
    "prag": "Prague",
    "praha": "Prague",
    "zürich": "Zürich",
    "zurich": "Zürich",
}
_COUNTRIES = (
    ("österreich", "Austria"),
    ("tschechien", "Czechia"),
    ("czechia", "Czechia"),
    ("czech republic", "Czechia"),
    ("austria", "Austria"),
    ("deutschland", "Germany"),
    ("germany", "Germany"),
    ("schweiz", "Switzerland"),
    ("switzerland", "Switzerland"),
)
_SKIP_TITLE = re.compile(
    r"^(?:guest favou?rites?|gäste-favorit|gaeste-favorit|superhost|rare find|"
    r"entire (?:rental unit|home|place)|gesamte unterkunft|private room|"
    r"show all photos|reviews?|bewertungen)$",
    re.IGNORECASE,
)


def _quote(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    return " ".join(match.group(0).split())


def _labeled(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for match in _LABELED.finditer(text or ""):
        found[match.group(1).lower()] = match.group(2).strip()
    return found


def _ui_elements(text: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for pattern in _UI_PATTERNS:
        for match in pattern.finditer(text or ""):
            quote = _quote(match)
            if quote and quote.lower() not in seen:
                seen.add(quote.lower())
                found.append(quote)
    return found


def _platform(text: str, source_url: str | None) -> tuple[str, str | None, str | None]:
    host = (urlparse(source_url or "").hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host:
        if "airbnb." in host or host.startswith("airbnb"):
            name, quote = "airbnb", host
        elif "booking." in host:
            name, quote = "booking", host
        elif "tripadvisor." in host:
            name, quote = "tripadvisor", host
        else:
            name, quote = "direct_website", source_url
        return name, source_url, quote
    blob = text or ""
    lowered = blob.lower()
    quote = None
    if "airbnb." in lowered or re.search(r"\bairbnb\b", lowered):
        name = "airbnb"
        quote = _quote(re.search(r"airbnb(?:\.[a-z.]+)?", blob, re.IGNORECASE))
    elif "booking." in lowered or re.search(r"\bbooking\.com\b", lowered):
        name = "booking"
        quote = _quote(re.search(r"booking(?:\.com)?", blob, re.IGNORECASE))
    elif "tripadvisor." in lowered or re.search(r"\btripadvisor\b", lowered):
        name = "tripadvisor"
        quote = _quote(re.search(r"tripadvisor(?:\.[a-z.]+)?", blob, re.IGNORECASE))
    elif source_url and source_url.lower().startswith(("http://", "https://")):
        name = "direct_website"
    elif re.search(r"\bkleinanzeigen\b|\bwillhaben\b|\bfacebook marketplace\b", lowered):
        name = "classifieds"
    else:
        name = "unknown"
    url_match = _URL.search(source_url or "") or _URL.search(text or "")
    return name, (_quote(url_match) if url_match else (source_url or None)), quote


def _listing_name(text: str, labels: dict[str, str]) -> str | None:
    if labels.get("name"):
        return labels["name"]
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    for index, line in enumerate(lines[:30]):
        if not re.search(r"guest favou?rite|gäste-favorit|gaeste-favorit", line, re.IGNORECASE):
            continue
        for candidate in lines[index + 1 : index + 5]:
            if _usable_title(candidate):
                return candidate
    return None


def _usable_title(line: str) -> bool:
    if not 8 <= len(line) <= 90 or line.startswith(("€", "http", "Name:")):
        return False
    if _SKIP_TITLE.match(line) or re.match(r"^\d", line):
        return False
    return "·" not in line and "•" not in line


def _count(raw: str) -> int:
    token = raw.replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", token):
        return int(token.replace(",", "").replace(".", ""))
    return int(float(token.replace(",", ".")))


def _city_country(text: str, labels: dict[str, str]) -> tuple[str | None, str | None, str | None]:
    city = labels.get("city")
    country = labels.get("country")
    district = None
    if not city:
        for match in re.finditer(r"\b([A-ZÄÖÜ][a-zäöüß\-]{3,}),\s*([A-Za-zÄÖÜäöüß\-]+)", text or ""):
            mapped = _CITIES.get(match.group(2).lower())
            if mapped:
                district = match.group(1)
                city = mapped
                break
        if not city:
            for match in re.finditer(r"[A-Za-zÄÖÜäöüß]{3,}", text or ""):
                mapped = _CITIES.get(match.group(0).lower())
                if mapped:
                    city = mapped
                    break
    if not country:
        lowered = (text or "").lower()
        for needle, value in _COUNTRIES:
            if re.search(rf"\b{re.escape(needle)}\b", lowered):
                country = value
                break
    return district, city, country


def _host_payment_text(text: str) -> str:
    """Drop platform safety notices so their payment words are not host requests."""
    return _SAFETY_SENTENCE.sub(" ", text or "")


def _payment(text: str) -> tuple[dict, dict[str, str]]:
    evidence: dict[str, str] = {}
    method = "unknown"
    via_platform = None
    host_text = _host_payment_text(text)
    found = (
        ("western_union", _WU),
        ("crypto", _CRYPTO),
        ("gift_card", _GIFT),
        ("paypal_friends", _PAYPAL),
        ("bank_transfer", _BANK),
    )
    for name, pattern in found:
        match = pattern.search(host_text)
        if match:
            method = name
            via_platform = False
            evidence["payment.requested_method"] = _quote(match) or ""
            break
    else:
        match = _PLATFORM_PAY.search(host_text)
        if match:
            method = "platform"
            via_platform = True
            evidence["payment.via_platform"] = _quote(match) or ""
            evidence["payment.requested_method"] = _quote(match) or ""
    amount = None
    charged = _NOT_CHARGED.search(text or "")
    if charged:
        amount = 0
        evidence["payment.amount_due_now"] = _quote(charged) or ""
    deadline = _quote(_DEADLINE.search(host_text))
    if deadline:
        evidence["payment.deadline_or_pressure_by_host"] = deadline
    off = _OFF_CONTACT.search(text or "")
    off_value = None
    if off:
        off_value = True
        evidence["payment.off_platform_contact_requested"] = _quote(off) or ""
    if via_platform is False:
        evidence["payment.via_platform"] = evidence.get("payment.requested_method", "")
    return (
        {
            "via_platform": via_platform,
            "amount_due_now": amount,
            "requested_method": method,
            "off_platform_contact_requested": off_value,
            "deadline_or_pressure_by_host": deadline,
        },
        evidence,
    )


def extract_listing(text: str, *, images_present: bool = False, source_url: str | None = None) -> dict:
    """Extract only strings and numbers that appear in the source."""
    blob = text or ""
    labels = _labeled(blob)
    evidence: dict[str, str] = {}
    platform, found_url, platform_quote = _platform(blob, source_url)
    if found_url:
        evidence["listing_id_or_url"] = found_url
    if platform_quote:
        evidence["platform"] = platform_quote
    elif platform == "direct_website" and found_url:
        evidence["platform"] = found_url

    name = _listing_name(blob, labels)
    if name:
        evidence["listing_name"] = name if labels.get("name") else name

    street_match = _STREET.search(blob) or _PLATZ.search(blob)
    street = " ".join(street_match.group(1).split()) if street_match else None
    if not street and labels.get("address"):
        street = labels["address"]
    district, city, country = _city_country(blob, labels)
    if street and street_match:
        evidence["address.street"] = " ".join(street_match.group(0).split())
    elif street and labels.get("address"):
        evidence["address.street"] = labels["address"]
    if district:
        evidence["address.district"] = district
    if city:
        evidence["address.city"] = labels.get("city") or city
    if country:
        evidence["address.country"] = labels.get("country") or country
    if street:
        precision = "exact" if re.search(r"\d", street) else "street"
    elif district:
        precision = "district"
    elif city:
        precision = "city"
    else:
        precision = "none"

    host_match = _HOSTED.search(blob)
    host_name = labels.get("host") or (_quote(host_match) and host_match.group(1).strip() if host_match else None)
    if host_name:
        evidence["host.name"] = labels.get("host") or _quote(host_match) or host_name
    years_match = _YEARS.search(blob)
    years = None
    if years_match:
        years = int(years_match.group(1) or years_match.group(2))
        evidence["host.years_hosting"] = _quote(years_match) or ""
    host_type = "unknown"
    business = re.search(r"\bhotel\b|\bgmbh\b|\bcompany\b|\bgewerbe\b", blob, re.IGNORECASE)
    if business:
        host_type = "business"
        evidence["host.type"] = _quote(business) or ""

    review_match = _REVIEW.search(blob)
    rating = None
    count = None
    if review_match:
        rating = float(review_match.group("rating").replace(",", "."))
        count = _count(review_match.group("count"))
        evidence["listing_reviews.count"] = _quote(review_match) or ""
        evidence["listing_reviews.rating"] = _quote(review_match) or ""
    dates = []
    for match in _DATE.finditer(blob):
        quote = _quote(match)
        if quote and quote not in dates:
            dates.append(quote)
        if len(dates) == 3:
            break
    if dates:
        evidence["listing_reviews.most_recent_dates"] = ", ".join(dates)

    night = _NIGHT.search(blob)
    per_night = None
    currency = ""
    if labels.get("price"):
        price_match = re.search(r"(\d+(?:[.,]\d+)?)\s*([A-Za-z]{3})?", labels["price"])
        if price_match:
            per_night = float(price_match.group(1).replace(",", "."))
            currency = (price_match.group(2) or "").upper()
            evidence["price.per_night"] = labels["price"]
    elif night:
        raw = night.group(1) or night.group(2)
        per_night = float(raw.replace(",", "."))
        evidence["price.per_night"] = _quote(night) or ""
    if not currency and re.search(r"€|\beur\b", blob, re.IGNORECASE):
        currency = "EUR"
    elif not currency and re.search(r"\$|\busd\b", blob, re.IGNORECASE):
        currency = "USD"

    payment, payment_evidence = _payment(blob)
    evidence.update(payment_evidence)
    cancel = _quote(_CANCEL.search(blob))
    if cancel:
        evidence["cancellation_policy"] = cancel

    contacts: list[str] = []
    for pattern in (_PHONE, _EMAIL):
        for match in pattern.finditer(blob):
            quote = _quote(match)
            if quote and quote not in contacts:
                contacts.append(quote)
    if contacts:
        evidence["external_contacts_in_text"] = ", ".join(contacts)

    ui = _ui_elements(blob)
    if ui:
        evidence["platform_ui_elements"] = "; ".join(ui)
    if images_present:
        photo = re.search(r"\bphotos?\b|\bfotos?\b|\bbilder\b", blob, re.IGNORECASE)
        evidence["images_present"] = _quote(photo) or "image file attached"

    return {
        "platform": platform,
        "listing_name": name,
        "listing_id_or_url": found_url,
        "address": {
            "street": street,
            "district": district,
            "city": city,
            "country": country,
            "precision": precision,
        },
        "host": {
            "name": host_name,
            "type": host_type,
            "years_hosting": years,
            "total_reviews": None,
            "rating": None,
            "verified_badges": [],
            "co_hosts": [],
        },
        "listing_reviews": {"count": count, "rating": rating, "most_recent_dates": dates},
        "price": {"total": None, "currency": currency, "nights": None, "per_night": per_night},
        "payment": payment,
        "cancellation_policy": cancel,
        "external_contacts_in_text": contacts,
        "images_present": bool(images_present),
        "platform_ui_elements": ui,
        "evidence": evidence,
    }
