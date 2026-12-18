"""Decide whether a website offers overnight stays. This runs before other site checks."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from .language import translate_quote

_STAY = re.compile(
    r"\b(rooms?|zimmer|apartments?|wohnung|ferienwohnung|beds?|bett|nights?|nacht|"
    r"check-?in|check-?out|anreise|room rates?|breakfast|frühstück|fruehstueck|"
    r"hotel|pension|hostel|guesthouse|bed and breakfast|campsite|chalet|farm stay|"
    r"buchung|buchen|availability)\b",
    re.IGNORECASE,
)
_RESTAURANT = re.compile(r"\b(restaurant|café|cafe|menu|speisekarte)\b", re.IGNORECASE)
_INTERMEDIARY = re.compile(
    r"\b(travel agency|reisebüro|property manager|thousands of (?:hotels|properties)|"
    r"compare prices|book hotels)\b",
    re.IGNORECASE,
)
_OTHER_TRAVEL = re.compile(
    r"\b(tourism board|tourist board|airline|car rental|mietwagen|travel blog|"
    r"event venue)\b",
    re.IGNORECASE,
)
_UNRELATED = re.compile(
    r"\b(add to cart|shopping cart|software|saas|source code|newsletter signup|"
    r"our products|pricing plans)\b",
    re.IGNORECASE,
)
_PARKED = re.compile(
    r"domain (?:is )?for sale|buy this domain|parked domain|under construction|"
    r"coming soon|diese domain|zum verkauf",
    re.IGNORECASE,
)
_FOLLOW = ("rooms", "zimmer", "booking", "buchen", "buchung", "about", "ueber-uns", "über-uns")


def link_labels(text: str, links: list[str]) -> list[str]:
    labels: list[str] = []
    for match in re.finditer(r"\[([^\]]{1,80})\]\((https?://[^)]+)\)", text or ""):
        labels.append(match.group(1))
    for url in links or []:
        path = urlparse(url).path.replace("-", " ").replace("/", " ")
        if path.strip():
            labels.append(path)
    return labels


def relevance_urls(links: list[str], page_url: str, limit: int = 3) -> list[str]:
    """Up to three same-site pages that can clarify an unclear home page."""
    host = (urlparse(page_url).hostname or "").lower().removeprefix("www.")
    ranked: list[tuple[int, str]] = []
    for url in links or []:
        other = (urlparse(url).hostname or "").lower().removeprefix("www.")
        if other != host:
            continue
        path = urlparse(url).path.lower()
        if path in {"", "/"}:
            continue
        for index, hint in enumerate(_FOLLOW):
            if hint in path:
                ranked.append((index, url))
                break
    ranked.sort(key=lambda item: item[0])
    found: list[str] = []
    for _, url in ranked:
        if url not in found:
            found.append(url)
        if len(found) == limit:
            break
    return found


def _quote_for(text: str, pattern: re.Pattern[str]) -> str:
    match = pattern.search(text or "")
    if not match:
        return ""
    start = (text or "").rfind(".", 0, match.start())
    end = (text or "").find(".", match.end())
    if start < 0:
        start = max(0, match.start() - 40)
    else:
        start += 1
    if end < 0:
        end = min(len(text or ""), match.end() + 40)
    return " ".join((text or "")[start:end].split())


def classify_site(text: str, links: list[str] | None = None, *, unreachable: bool = False) -> dict:
    """Classify one home page. The reason is English. Quotes stay original."""
    if unreachable:
        return {
            "category": "unreachable",
            "offers_overnight_stays": False,
            "confidence": "high",
            "evidence": [],
            "reason": "The website could not be read.",
        }
    blob = f"{text or ''}\n{' '.join(link_labels(text or '', links or []))}"
    stay = len(_STAY.findall(blob))
    restaurant = bool(_RESTAURANT.search(blob))
    parked = bool(_PARKED.search(blob))
    intermediary = bool(_INTERMEDIARY.search(blob))
    other_travel = bool(_OTHER_TRAVEL.search(blob))
    unrelated = bool(_UNRELATED.search(blob))
    evidence = []
    quote = _quote_for(blob, _STAY) or _quote_for(blob, _PARKED) or _quote_for(blob, _UNRELATED)
    if quote:
        evidence.append({"quote": quote, "translation": translate_quote(quote)})

    if parked and stay < 2:
        category = "parked_or_empty"
        offers = False
        confidence = "high"
        reason = "The page looks parked, for sale, or nearly empty."
    elif stay >= 2 or (restaurant and stay >= 1):
        category = "accommodation_provider"
        offers = True
        confidence = "high" if stay >= 3 or len(blob) > 400 else "medium"
        reason = "The page describes overnight stays."
    elif intermediary and stay >= 1:
        category = "accommodation_intermediary"
        offers = True
        confidence = "medium"
        reason = "The page offers stays through an intermediary rather than one property."
    elif other_travel and stay == 0:
        category = "travel_related_other"
        offers = False
        confidence = "medium"
        reason = "The page is about travel, but not overnight accommodation."
    elif unrelated and stay == 0:
        category = "unrelated"
        offers = False
        confidence = "high" if len(blob) > 200 else "medium"
        reason = "The page is not about overnight accommodation."
    elif stay == 1:
        category = "accommodation_provider"
        offers = True
        confidence = "low"
        reason = "The home page only hints at overnight stays."
    elif len((text or "").strip()) < 40:
        category = "parked_or_empty"
        offers = False
        confidence = "low"
        reason = "The page has almost no content."
    else:
        category = "unrelated"
        offers = False
        confidence = "low"
        reason = "The home page does not show overnight accommodation."
    return {
        "category": category,
        "offers_overnight_stays": offers,
        "confidence": confidence,
        "evidence": evidence,
        "reason": reason,
    }


NOT_ASSESSED_MESSAGE = (
    "This website does not appear to offer accommodation, so it cannot be used to verify "
    "this listing. Please check that you entered the property's own website."
)
