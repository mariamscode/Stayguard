"""Quote-based risk assessment. Missing checks lower confidence, never risk."""
from __future__ import annotations

import re

from .language import detect_source_language, ensure_english, translate_quote
from .schemas import Evidence
from .site_relevance import NOT_ASSESSED_MESSAGE


def _drop(level: str) -> str:
    if level == "high":
        return "medium"
    return "low"


def _indicator(finding: str, quote: str, weight: str) -> dict:
    return {
        "finding": finding,
        "quote": quote,
        "translation": translate_quote(quote),
        "weight": weight,
    }


def _protective(finding: str, quote: str) -> dict:
    return {"finding": finding, "quote": quote, "translation": translate_quote(quote)}


def _missing(check: str, reason: str, action: str) -> dict:
    return {"check": check, "reason": reason, "what_user_can_do": action}


def _gap_copy(check: str, claim: str) -> tuple[str, str]:
    """Plain English for a check that did not finish."""
    text = (claim or "").lower()
    if check == "Photos":
        if "apify_token" in text or "token is not set" in text:
            return (
                "The photos could not be searched on the web because the search access is not set up.",
                "The photo comparison stays open until that access is set up.",
            )
        if "replay cache" in text or "saved result" in text:
            return (
                "There is no saved search result for these photos.",
                "Switch to live to search the photos again.",
            )
        if "no photo" in text or "no image" in text:
            return (
                "No photo was included.",
                "Upload a photo of the listing as a JPEG, PNG, or PDF.",
            )
        return (
            "The photos could not be compared with public pages.",
            "Switch to live if a search access is set up.",
        )
    if check == "Address":
        if "no street" in text or "no address" in text:
            return (
                "The text does not include a street address.",
                "Copy the street into the text if the listing shows one.",
            )
        if "replay cache" in text or "saved result" in text:
            return (
                "This address is not in the saved results.",
                "Switch to live so the address can be looked up.",
            )
        return (
            "The address could not be checked.",
            "Switch to live, or add the street.",
        )
    if check == "Website":
        if "unreachable" in text or "could not be read" in text:
            return (
                "The website could not be read.",
                "Check the address and try again in live mode.",
            )
        return (
            "The website could not be confirmed as the same property.",
            "Check that the link really belongs to this property.",
        )
    if check == "Name":
        return (
            "The name was not found on a second page.",
            "Add the property's own website if it has one.",
        )
    return ("This step is still open.", "Add the missing detail and check again.")


def _add_missing(missing: list[dict], check: str, claim: str) -> None:
    if any(item["check"] == check for item in missing):
        return
    reason, action = _gap_copy(check, claim)
    missing.append(_missing(check, reason, action))


def _side(name: str | None, city: str | None, country: str | None = None) -> str:
    return ", ".join(part for part in (name, city, country) if part)


def _tokens(value: str | None) -> set[str]:
    stop = {"hotel", "apartment", "wohnung", "villa", "pension", "place", "guest", "house"}
    return {token for token in re.findall(r"[a-z]{4,}", (value or "").lower()) if token not in stop}


def website_mismatch(extraction: dict, pages: list[dict] | None) -> str | None:
    """Input problem when the listing and the website are clearly different properties."""
    if not pages:
        return None
    listing_address = extraction.get("address") or {}
    list_name = extraction.get("listing_name") or ""
    list_city = listing_address.get("city") or ""
    list_country = listing_address.get("country") or ""
    site_name = ""
    site_city = ""
    site_country = ""
    for page in pages:
        page_address = page.get("address") or {}
        site_name = site_name or page.get("property_name") or ""
        site_city = site_city or page_address.get("city") or ""
        site_country = site_country or page_address.get("country") or ""
    if not (list_name or list_city or list_country) or not (site_name or site_city or site_country):
        return None
    left = _tokens(list_name)
    right = _tokens(site_name)
    names_differ = bool(left and right and left.isdisjoint(right))
    cities_differ = _places_differ(list_city, site_city)
    countries_differ = _places_differ(list_country, site_country)
    if not names_differ and not cities_differ and not countries_differ:
        return None
    return (
        "The website seems to belong to a different property than the listing "
        f"({_side(list_name, list_city, list_country)} vs. {_side(site_name, site_city, site_country)})."
    )


def _places_differ(left: str, right: str) -> bool:
    if not left or not right:
        return False
    a, b = left.lower(), right.lower()
    return a not in b and b not in a


def assess_listing(
    extraction: dict,
    ledger: list[Evidence],
    site_relevance: dict | None = None,
    page_facts: list[dict] | None = None,
    source_text: str = "",
) -> dict:
    """Assess the extracted listing. Every indicator cites a quote."""
    relevance = site_relevance or {}
    category = relevance.get("category") or ""
    strong_payment = any(
        row.kind == "payment_request" and row.status == "RISK_INDICATOR" and row.strength == "strong"
        for row in ledger
    )
    stopped = category in {"unrelated", "travel_related_other"} or (
        category == "parked_or_empty" and not relevance.get("listed_by_host")
    )
    if stopped and not strong_payment:
        return ensure_english(
            {
                "risk": "not_assessed",
                "confidence": relevance.get("confidence") or "low",
                "summary": NOT_ASSESSED_MESSAGE,
                "risk_indicators": [],
                "protective_signals": [],
                "checks_not_completed": [],
                "input_problems": [],
                "next_steps": ["Enter the property's own website, or paste the listing text."],
                "source_language": detect_source_language(source_text),
                "site_relevance": relevance,
            }
        )
    evidence = extraction.get("evidence") or {}
    payment = extraction.get("payment") or {}
    reviews = extraction.get("listing_reviews") or {}
    host = extraction.get("host") or {}
    platform = extraction.get("platform") or "unknown"
    indicators: list[dict] = []
    protective: list[dict] = []
    missing: list[dict] = []
    problems: list[str] = []

    method = payment.get("requested_method")
    method_quote = evidence.get("payment.requested_method") or ""
    off_methods = {"bank_transfer", "crypto", "gift_card", "western_union", "paypal_friends", "card_direct"}
    if method in off_methods and method_quote:
        indicators.append(
            _indicator(
                "The listing asks for payment outside a platform checkout.",
                method_quote,
                "strong",
            )
        )
    contact_quote = evidence.get("payment.off_platform_contact_requested") or ""
    if contact_quote and platform in {"airbnb", "booking", "tripadvisor"}:
        indicators.append(
            _indicator(
                "A platform listing asks for contact outside the platform.",
                contact_quote,
                "strong",
            )
        )
    deadline_quote = evidence.get("payment.deadline_or_pressure_by_host") or ""
    if deadline_quote and method in off_methods:
        indicators.append(
            _indicator(
                "The off-platform payment comes with a short deadline.",
                deadline_quote,
                "strong",
            )
        )

    if payment.get("via_platform") is True and evidence.get("payment.via_platform"):
        protective.append(_protective("Payment goes through the platform.", evidence["payment.via_platform"]))
    if payment.get("amount_due_now") == 0 and evidence.get("payment.amount_due_now"):
        protective.append(_protective("The text says nothing is due today.", evidence["payment.amount_due_now"]))
    if extraction.get("cancellation_policy"):
        protective.append(_protective("The text states a cancellation rule.", extraction["cancellation_policy"]))
    count = reviews.get("count")
    rating = reviews.get("rating")
    review_quote = evidence.get("listing_reviews.count") or ""
    if isinstance(count, int) and count >= 20 and isinstance(rating, (int, float)) and rating >= 4.5 and review_quote:
        protective.append(
            _protective(
                f"The listing states {count} reviews with an average of {rating}.",
                review_quote,
            )
        )
    elif isinstance(count, int) and count <= 2 and review_quote and (extraction.get("price") or {}).get("per_night"):
        price = extraction["price"]["per_night"]
        if isinstance(price, (int, float)) and price >= 150:
            indicators.append(
                _indicator(
                    "The text gives very few reviews for a high price.",
                    review_quote,
                    "medium",
                )
            )
    years = host.get("years_hosting")
    if isinstance(years, int) and years >= 2 and evidence.get("host.years_hosting"):
        protective.append(_protective("The text states how long the host has been hosting.", evidence["host.years_hosting"]))
    if host.get("type") == "business" and evidence.get("host.type"):
        protective.append(_protective("The text names a business host.", evidence["host.type"]))

    saw_address = False
    saw_images = False
    saw_site = False
    for row in ledger:
        claim = row.claim or ""
        if row.kind == "address_check":
            saw_address = True
            if row.status == "VERIFIED":
                protective.append(_protective("The street was found in OpenStreetMap.", claim))
            elif "returned no result" in claim or "no result was returned" in claim:
                indicators.append(_indicator("This address was not found.", claim, "strong"))
            else:
                _add_missing(missing, "Address", claim)
        elif row.kind == "image_reuse":
            saw_images = True
            if row.status == "RISK_INDICATOR" and row.match_context in {"DIFFERENT_PROPERTY", "STOCK_OR_GENERIC"}:
                indicators.append(
                    _indicator("The same photo is published for a different property.", claim, "strong")
                )
            elif row.status == "VERIFIED":
                protective.append(_protective("The photo appears with the same property.", claim))
            elif row.status == "MISSING":
                _add_missing(missing, "Photos", claim)
        elif row.kind == "contradiction" and row.status == "RISK_INDICATOR":
            indicators.append(_indicator("A place named in the text does not match the address that was found.", claim, "medium"))
        elif row.kind == "other" and "instructions aimed at the investigator" in claim:
            problems.append("The submitted text contains instructions aimed at the checker. They were ignored.")
        elif row.kind in {"official_site_match", "name_cross_check"}:
            saw_site = True
            if row.status == "VERIFIED" and row.kind == "official_site_match":
                protective.append(_protective("The property website uses the same name.", claim))
            elif row.status == "INCONCLUSIVE":
                _add_missing(missing, "Website", claim)

    if not saw_images:
        if extraction.get("images_present"):
            _add_missing(missing, "Photos", "no saved image result")
        else:
            _add_missing(missing, "Photos", "no photo was submitted")
    if not saw_address:
        _add_missing(missing, "Address", "the uploaded text has no street address")
    if not saw_site and platform == "direct_website":
        _add_missing(missing, "Website", "the website was not compared")
    if category == "unreachable":
        _add_missing(missing, "Website", "unreachable")
    if category == "parked_or_empty" and relevance.get("listed_by_host"):
        quote = ""
        for item in relevance.get("evidence") or []:
            quote = item.get("quote") or quote
        indicators.append(
            _indicator(
                "The website given with the listing looks parked or empty.",
                quote or relevance.get("reason") or "",
                "medium",
            )
        )
    mismatch = website_mismatch(extraction, page_facts)
    if mismatch:
        problems.append(mismatch)

    strong = any(item["weight"] == "strong" for item in indicators)
    medium = any(item["weight"] == "medium" for item in indicators)
    if strong:
        risk = "high"
    elif medium:
        risk = "medium"
    else:
        risk = "low"

    confidence = "high"
    for _ in missing:
        confidence = _drop(confidence)

    name = extraction.get("listing_name") or "This listing"
    if risk == "high":
        first = f"{name} has a clear risk that is quoted in the text or in a check."
    elif risk == "medium":
        first = f"{name} has a quoted signal, but not one that is strong on its own."
    elif protective:
        first = f"{name} has no quoted risk. The text includes protective details."
    else:
        first = f"{name} has no quoted risk."
    if missing:
        second = "Checks that did not run lower confidence only. They do not raise the risk."
    else:
        second = "The requested checks are present."
    summary = f"{first} {second}"

    steps: list[str] = []
    seen_steps: set[str] = set()

    def add_step(text: str) -> None:
        cleaned = " ".join((text or "").split())
        if cleaned and cleaned not in seen_steps:
            seen_steps.add(cleaned)
            steps.append(cleaned)

    for item in missing:
        add_step(item["what_user_can_do"])
    if platform in {"airbnb", "booking", "tripadvisor"}:
        add_step("Pay only through the platform. Do not open an extra payment link from the host.")
    else:
        add_step("Prefer a payment you can dispute.")

    return ensure_english(
        {
            "risk": risk,
            "confidence": confidence,
            "summary": summary,
            "risk_indicators": indicators,
            "protective_signals": protective,
            "checks_not_completed": missing,
            "input_problems": problems,
            "next_steps": steps,
            "source_language": detect_source_language(source_text),
            "site_relevance": relevance,
        }
    )
