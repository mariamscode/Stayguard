"""Local phone and email consistency check. This tool never places a call."""
from __future__ import annotations

import re
from urllib.parse import urlparse

import phonenumbers
from phonenumbers import PhoneNumberType, number_type

from .. import config
from ..schemas import ToolResult
from ..state import InvestigationState, normalize_url

_PHONE = re.compile(r"\+\d[\d\s().-]{6,}\d")
_EMAIL = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.IGNORECASE)
_COUNTRY_REGION = {
    "austria": "AT",
    "österreich": "AT",
    "oesterreich": "AT",
    "germany": "DE",
    "deutschland": "DE",
    "switzerland": "CH",
    "schweiz": "CH",
    "united kingdom": "GB",
    "uk": "GB",
    "great britain": "GB",
    "france": "FR",
    "frankreich": "FR",
    "italy": "IT",
    "italien": "IT",
    "spain": "ES",
    "spanien": "ES",
    "united states": "US",
    "usa": "US",
}
_CITY_REGION = {
    "wien": "AT",
    "vienna": "AT",
    "salzburg": "AT",
    "graz": "AT",
    "linz": "AT",
    "berlin": "DE",
    "munich": "DE",
    "münchen": "DE",
    "muenchen": "DE",
    "zurich": "CH",
    "zürich": "CH",
}
_PREMIUM = {PhoneNumberType.PREMIUM_RATE, PhoneNumberType.SHARED_COST}


def _region_hint(country: str | None, city: str | None) -> str | None:
    if country:
        mapped = _COUNTRY_REGION.get(country.strip().lower())
        if mapped:
            return mapped
    if city:
        return _CITY_REGION.get(city.strip().lower())
    return None


def _host(url: str | None) -> str:
    if not url:
        return ""
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _domains_match(email_domain: str, site_host: str) -> bool:
    if not email_domain or not site_host:
        return False
    return (
        email_domain == site_host
        or site_host.endswith("." + email_domain)
        or email_domain.endswith("." + site_host)
    )


def check_contact(
    state: InvestigationState,
    phone: str | None = None,
    email: str | None = None,
) -> dict:
    """Compare contact details with the claimed country and website. Never raises."""
    try:
        facts = state.facts
        text = str(state.extra.get("listing_text") or "")
        phones = []
        if phone:
            phones.append(phone)
        elif facts and facts.contact:
            phones.extend(_PHONE.findall(facts.contact))
        if not phones:
            phones = _PHONE.findall(text)
        emails = []
        if email:
            emails.append(email)
        elif facts and facts.contact:
            emails.extend(_EMAIL.findall(facts.contact))
        if not emails:
            emails = _EMAIL.findall(text)
        website = state.extra.get("optional_url") or None
        site_host = _host(str(website) if website else "")
        expected = _region_hint(
            facts.country if facts else None,
            facts.city if facts else None,
        )
        findings: list[dict] = []
        seen_phone = False
        for raw in phones:
            if seen_phone:
                break
            seen_phone = True
            try:
                parsed = phonenumbers.parse(raw, expected)
            except phonenumbers.NumberParseException:
                findings.append(
                    {
                        "code": "phone_unparsed",
                        "status": "INCONCLUSIVE",
                        "strength": "weak",
                        "kind": "other",
                        "claim": "A phone number was present but could not be parsed.",
                    }
                )
                continue
            if not phonenumbers.is_valid_number(parsed):
                findings.append(
                    {
                        "code": "phone_invalid",
                        "status": "INCONCLUSIVE",
                        "strength": "weak",
                        "kind": "other",
                        "claim": "The phone number is not a valid number for its country code.",
                    }
                )
                continue
            if number_type(parsed) in _PREMIUM:
                findings.append(
                    {
                        "code": "premium_number",
                        "status": "RISK_INDICATOR",
                        "strength": "moderate",
                        "kind": "other",
                        "claim": "The listed phone number is a premium or shared-cost number.",
                    }
                )
            region = phonenumbers.region_code_for_number(parsed)
            if expected and region and region != expected:
                findings.append(
                    {
                        "code": "phone_country_mismatch",
                        "status": "RISK_INDICATOR",
                        "strength": "moderate",
                        "kind": "other",
                        "claim": (
                            f"The phone number is registered in {region}, "
                            f"while the listing places the property in {expected}."
                        ),
                    }
                )
        if emails and site_host:
            domain = emails[0].split("@", 1)[1].lower()
            website_seen = bool(website and normalize_url(str(website)) in state.seen_urls)
            if _domains_match(domain, site_host) and website_seen and not state.extra.get("page_is_listing"):
                findings.append(
                    {
                        "code": "email_domain_match",
                        "status": "VERIFIED",
                        "strength": "weak",
                        "kind": "other",
                        "claim": "The contact email domain matches the property website.",
                        "source_url": normalize_url(str(website)),
                    }
                )
            elif not _domains_match(domain, site_host):
                findings.append(
                    {
                        "code": "email_domain_mismatch",
                        "status": "RISK_INDICATOR",
                        "strength": "moderate",
                        "kind": "other",
                        "claim": "The contact email domain does not match the property website.",
                    }
                )
        listing_url = "stayguard://listing"
        sources = [listing_url] if listing_url in state.seen_urls else []
        for finding in findings:
            extra = finding.get("source_url")
            if extra and extra in state.seen_urls and extra not in sources:
                sources.append(extra)
        return ToolResult(
            ok=True,
            data={
                "findings": findings,
                "phone_checked": bool(phones),
                "email_checked": bool(emails),
                "called": False,
            },
            source_urls=sources,
            cached=config.replay(),
        ).model_dump()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
