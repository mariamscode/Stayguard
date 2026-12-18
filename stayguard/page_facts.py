"""Literal facts from one accommodation web page. This does not judge the page."""
from __future__ import annotations

import re
from urllib.parse import urlparse

_STREET = re.compile(
    r"\b([A-ZÄÖÜa-zäöüß][\wÄÖÜäöüß.\-]*(?:straße|strasse|gasse|weg|ring|allee|street|road)"
    r"\s+\d{1,4}[a-zA-Z]?)\b",
    re.IGNORECASE,
)
_POSTAL = re.compile(
    r"\b(?P<postal>\d{4,5})[ \t]+(?P<city>[A-ZÄÖÜ][\wÄÖÜäöüß\-]+)"
)
_REGION = re.compile(
    r"\b(Kärnten|Kaernten|Tirol|Salzburg|Steiermark|Oberösterreich|Oberoesterreich|"
    r"Niederösterreich|Niederoesterreich|Vorarlberg|Burgenland|Wien|Bayern|Bavaria)\b"
)
_COUNTRY = re.compile(r"\b(Österreich|Oesterreich|Austria|Deutschland|Germany|Schweiz|Switzerland)\b")
_PHONE = re.compile(
    r"(?:\+\d{1,3}[\s/().-]*|\b0[\s/().-]+)(?:\(0\)[\s/().-]*)?(?:\d[\d\s/().-]{5,}\d)"
)
_EMAIL = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.IGNORECASE)
_VAT = re.compile(
    r"(?:UID|USt-?IdNr\.?|VAT|ATU)\s*[:\s-]*([A-Z]{2}\s?[A-Z0-9]{8,12})|\b(ATU\d{8}|DE\d{9})\b",
    re.IGNORECASE,
)
_REGISTER = re.compile(r"\b(FN\s*\d+\s*[a-z]?|HRB\s*\d+|Firmenbuch(?:nummer)?\s*\d+[a-z]?)\b", re.IGNORECASE)
_CHAMBER = re.compile(
    r"(Wirtschaftskammer[^\n,.]{0,40}|Landesgericht[^\n,.]{0,40}|Amtsgericht[^\n,.]{0,40})",
    re.IGNORECASE,
)
_LEGAL = re.compile(
    r"([A-ZÄÖÜ][\wÄÖÜäöüß&\-'. ]{1,60}?"
    r"(?:GmbH\s*(?:&\s*Co\.?\s*KG)?|KG|OG|AG|e\.U\.|GesmbH|Ltd\.?|Inc\.?|SARL))",
)
_IBAN = re.compile(r"\b([A-Z]{2}\d{2}(?:\s?[A-Z0-9]){11,30})\b")
_HOLDER = re.compile(
    r"(?:Kontoinhaber(?:in)?|Account holder)\s*[:\-]\s*([A-ZÄÖÜ][\wÄÖÜäöüß\-'. ]{2,60})",
    re.IGNORECASE,
)
_ENGINE_HOSTS = (
    "dirs21.com",
    "profitroom.com",
    "synxis.com",
    "travelclick.com",
    "secure-hotel-booking.com",
    "busyrooms.com",
    "mews.com",
    "seekda.com",
    "cultuzz.com",
    "vertical-booking.com",
    "simplebooking.it",
)
_PLATFORM_HOSTS = ("booking.com", "airbnb.", "tripadvisor.")
_PAY_WORDS = (
    ("Barzahlung", re.compile(r"\bBarzahlung\b|\bbar\b", re.IGNORECASE)),
    ("Kreditkarte", re.compile(r"Kreditkarte|credit card", re.IGNORECASE)),
    ("Visa", re.compile(r"\bVisa\b")),
    ("Mastercard", re.compile(r"\bMastercard\b", re.IGNORECASE)),
    ("American Express", re.compile(r"American Express|\bAmex\b", re.IGNORECASE)),
    ("PayPal", re.compile(r"\bPayPal\b", re.IGNORECASE)),
    ("Überweisung", re.compile(r"Überweisung|Ueberweisung|bank transfer", re.IGNORECASE)),
    ("EPS", re.compile(r"\bEPS\b")),
    ("Rechnung", re.compile(r"\bRechnung\b", re.IGNORECASE)),
)
_PREPAY = re.compile(r"Anzahlung|Vorauskasse|Vorauszahlung|im Voraus|prepayment|deposit", re.IGNORECASE)
_NO_PREPAY = re.compile(r"keine Anzahlung|no prepayment|no deposit", re.IGNORECASE)
_SHARE = re.compile(r"\b(\d{1,3}\s*%)")
_PRESSURE = re.compile(
    r"sofort\s+(?:überweisen|ueberweisen|zahlen)|"
    r"innerhalb von \d+\s+stunden|"
    r"nur heute|"
    r"zahlung außerhalb|zahlung ausserhalb|"
    r"western union|bitcoin|geschenkkarte",
    re.IGNORECASE,
)
_NOT_PRESSURE = re.compile(
    r"cookie|newsletter|book now|jetzt buchen|buchen sie|angebot der woche|popup|pop-up",
    re.IGNORECASE,
)
_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)
_PROPERTY = re.compile(
    r"(?m)^[ \t]*((?:Hotel|Pension|Villa|Gasthof|Apartments?|Ferienwohnungen?)"
    r"[ \t]+[A-ZÄÖÜ][\wÄÖÜäöüß\-']+(?:[ \t]+[A-ZÄÖÜ][\wÄÖÜäöüß\-']+){0,3})[ \t]*$"
)


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    text = " ".join(value.split()).strip(" .,;")
    return text or None


def _quote(match: re.Match[str] | None) -> str | None:
    if not match:
        return None
    return _clean(match.group(0))


def _page_type(url: str, text: str) -> str:
    path = (urlparse(url).path or "/").lower()
    checks = (
        ("imprint", ("impressum", "imprint")),
        ("contact", ("kontakt", "contact")),
        ("terms", ("agb", "terms", "bedingungen")),
        ("privacy", ("datenschutz", "privacy")),
        ("about", ("ueber-uns", "über-uns", "about")),
        ("rooms", ("zimmer", "rooms", "suiten", "suites")),
        ("booking", ("buchen", "booking", "reserv")),
    )
    if path in {"", "/"}:
        return "home"
    for kind, needles in checks:
        if any(needle in path for needle in needles):
            return kind
    head = (text or "")[:400].lower()
    for kind, needles in checks:
        if any(needle in head for needle in needles):
            return kind
    return "other"


def _links(text: str, url: str) -> list[str]:
    own = (urlparse(url).geturl() or "").rstrip("/")
    found: list[str] = []
    seen: set[str] = set()
    for match in _URL.finditer(text or ""):
        link = match.group(0).rstrip(".,)")
        key = link.rstrip("/")
        if key == own or key in seen:
            continue
        seen.add(key)
        found.append(link)
        if len(found) == 40:
            break
    return found


def _booking(text: str, links: list[str]) -> tuple[str, str | None, str | None]:
    blob = text or ""
    for link in links:
        host = (urlparse(link).hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        if any(engine in host for engine in _ENGINE_HOSTS):
            return "booking_engine", host, link
        if any(platform in host for platform in _PLATFORM_HOSTS):
            return "external_platform", host, link
    if re.search(r"Anfrageformular|eine Anfrage|inquiry form", blob, re.IGNORECASE):
        match = re.search(r".{0,40}(?:Anfrageformular|eine Anfrage|inquiry form).{0,40}", blob, re.IGNORECASE)
        return "inquiry_form", None, _quote(match)
    if re.search(r"(?:per|via)\s+E-?Mail\s+buchen|Buchung per E-?Mail", blob, re.IGNORECASE):
        match = re.search(r".{0,20}(?:per|via)\s+E-?Mail\s+buchen.{0,20}|Buchung per E-?Mail", blob, re.IGNORECASE)
        return "email", None, _quote(match)
    if re.search(r"telefonisch buchen|Buchung unter\s+\+", blob, re.IGNORECASE):
        match = re.search(r".{0,20}telefonisch buchen.{0,30}|Buchung unter\s+\+[\d\s]+", blob, re.IGNORECASE)
        return "phone", None, _quote(match)
    return "unknown", None, None


def _payments(text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for label, pattern in _PAY_WORDS:
        match = pattern.search(text or "")
        if match and label not in seen:
            seen.add(label)
            found.append((label, _quote(match) or label))
    return found


def _pressure(text: str) -> list[str]:
    quotes: list[str] = []
    for sentence in re.split(r"(?<=[.!\n])\s+", text or ""):
        if not _PRESSURE.search(sentence) or _NOT_PRESSURE.search(sentence):
            continue
        quote = _clean(sentence)
        if quote and len(quote.split()) >= 4 and quote not in quotes:
            quotes.append(quote)
    return quotes


def _prepayment(text: str) -> tuple[dict, str | None]:
    no_need = _NO_PREPAY.search(text or "")
    if no_need:
        return {"required": False, "share": None, "deadline": None}, _quote(no_need)
    match = _PREPAY.search(text or "")
    if not match:
        return {"required": None, "share": None, "deadline": None}, None
    window = (text or "")[max(0, match.start() - 60) : match.end() + 80]
    share_match = _SHARE.search(window)
    deadline = None
    deadline_match = re.search(r"(bei Buchung|innerhalb von \d+\s+\w+|bis \d{1,2}\.\d{1,2}\.\d{2,4})", window, re.IGNORECASE)
    if deadline_match:
        deadline = _quote(deadline_match)
    return {
        "required": True,
        "share": _quote(share_match),
        "deadline": deadline,
    }, _quote(match)


def extract_page(text: str, url: str) -> dict:
    """Extract only strings that appear on this page."""
    blob = text or ""
    evidence: dict[str, str] = {}
    page_type = _page_type(url, blob)
    evidence["page_type"] = url or page_type
    evidence["url"] = url

    name_match = _PROPERTY.search(blob)
    property_name = _clean(name_match.group(1)) if name_match else None
    if property_name:
        evidence["property_name"] = property_name

    legal_match = _LEGAL.search(blob)
    legal_entity = _clean(legal_match.group(1)) if legal_match else None
    if legal_entity:
        evidence["legal_entity"] = legal_entity

    street = _clean(_STREET.search(blob).group(1)) if _STREET.search(blob) else None
    postal_match = _POSTAL.search(blob)
    postal = postal_match.group("postal") if postal_match else None
    city = _clean(postal_match.group("city")) if postal_match else None
    region = _clean(_REGION.search(blob).group(1)) if _REGION.search(blob) else None
    country_match = _COUNTRY.search(blob)
    country = _clean(country_match.group(1)) if country_match else None
    if street:
        evidence["address.street"] = street
    if postal:
        evidence["address.postal_code"] = postal
    if city:
        evidence["address.city"] = f"{postal} {city}".strip()
    if region:
        evidence["address.region"] = region
    if country:
        evidence["address.country"] = country

    phones = []
    for match in _PHONE.finditer(blob):
        number = _clean(match.group(0))
        if number and number not in phones:
            phones.append(number)
    if phones:
        evidence["phones"] = " | ".join(phones)
    emails = []
    for match in _EMAIL.finditer(blob):
        mail = match.group(0)
        if mail not in emails:
            emails.append(mail)
    if emails:
        evidence["emails"] = " | ".join(emails)

    vat_match = _VAT.search(blob)
    vat_id = None
    if vat_match:
        vat_id = _clean(vat_match.group(1) or vat_match.group(2))
        if vat_id:
            vat_id = vat_id.replace(" ", "").upper()
            evidence["vat_id"] = _quote(vat_match) or vat_id
    register_match = _REGISTER.search(blob)
    register_no = _clean(register_match.group(1)) if register_match else None
    if register_no:
        evidence["company_register_no"] = register_no
    chamber_match = _CHAMBER.search(blob)
    chamber = _clean(chamber_match.group(1)) if chamber_match else None
    if chamber:
        evidence["chamber_or_authority"] = chamber

    links = _links(blob, url)
    if links:
        evidence["external_links"] = links[0]
    method, engine, method_quote = _booking(blob, links)
    if method != "unknown" and method_quote:
        evidence["booking_method"] = method_quote
    if engine:
        evidence["booking_engine_domain"] = engine

    pay_hits = _payments(blob)
    payment_methods = [label for label, _quote_text in pay_hits]
    if pay_hits:
        evidence["payment_methods"] = " | ".join(quote for _, quote in pay_hits)

    iban_match = _IBAN.search(blob)
    iban = _clean(iban_match.group(1)).replace(" ", "") if iban_match else None
    holder_match = _HOLDER.search(blob)
    holder = _clean(holder_match.group(1)) if holder_match else None
    bank_country = iban[:2] if iban else None
    if iban:
        evidence["bank_details.iban"] = iban
        evidence["bank_details.bank_country"] = iban
    if holder:
        evidence["bank_details.account_holder"] = _quote(holder_match) or holder

    prepayment, prepay_quote = _prepayment(blob)
    if prepay_quote:
        evidence["prepayment.required"] = prepay_quote
    if prepayment.get("share"):
        evidence["prepayment.share"] = prepayment["share"]
    if prepayment.get("deadline"):
        evidence["prepayment.deadline"] = prepayment["deadline"]

    pressure = _pressure(blob)
    if pressure:
        evidence["pressure_language"] = " | ".join(pressure)

    return {
        "url": url or None,
        "page_type": page_type,
        "property_name": property_name,
        "legal_entity": legal_entity,
        "address": {
            "street": street,
            "postal_code": postal,
            "city": city,
            "region": region,
            "country": country,
        },
        "phones": phones,
        "emails": emails,
        "vat_id": vat_id,
        "company_register_no": register_no,
        "chamber_or_authority": chamber,
        "booking_method": method,
        "booking_engine_domain": engine,
        "payment_methods": payment_methods,
        "bank_details": {
            "iban": iban,
            "account_holder": holder,
            "bank_country": bank_country,
        },
        "prepayment": prepayment,
        "pressure_language": pressure,
        "external_links": links,
        "evidence": evidence,
    }
