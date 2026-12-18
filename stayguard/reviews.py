"""Read ratings and review text that the user uploaded. Never opens a booking site."""
from __future__ import annotations

import re
from dataclasses import dataclass

_GUEST_FAVORITE = re.compile(r"guest favorite|gäste-favorit|gaeste-favorit|gaste-favorit", re.IGNORECASE)
_COMBO = re.compile(
    r"(?P<rating>\d(?:[.,]\d{1,2}))\s*(?:[·•|/]|out of\s*5|von\s*5)?\s*"
    r"(?P<count>\d{1,3}(?:[.,]\d{3})*|\d+)\s*"
    r"(?P<word>reviews?|bewertungen|bewertung)",
    re.IGNORECASE,
)
_SPLIT = re.compile(
    r"(?P<rating>\d(?:[.,]\d{1,2}))\s*[\r\n]+\s*"
    r"(?P<count>\d{1,3}(?:[.,]\d{3})*|\d+)\s*"
    r"(?P<word>reviews?|bewertungen|bewertung)",
    re.IGNORECASE,
)
_COUNT_ONLY = re.compile(
    r"(?P<count>\d{1,3}(?:[.,]\d{3})*|\d+)\s*(?P<word>reviews?|bewertungen|bewertung)",
    re.IGNORECASE,
)
_REVIEW_WORD = re.compile(r"reviews?|bewertungen|bewertung", re.IGNORECASE)
_OFF_PLATFORM = re.compile(
    r"pay outside|paid outside|off[- ]platform|not through airbnb|"
    r"außerhalb (?:von |der )?airbnb|ausserhalb (?:von |der )?airbnb|"
    r"bar (?:an den )?gastgeber|western union|moneygram|"
    r"bank transfer|überweisung|ueberweisung|paypal",
    re.IGNORECASE,
)
_MISMATCH = re.compile(
    r"not as described|nicht wie beschrieben|"
    r"photos? (?:were |was )?(?:misleading|wrong)|"
    r"fotos? entsprechen nicht|andere wohnung|different (?:apartment|flat|place)",
    re.IGNORECASE,
)
_ACCESS = re.compile(
    r"could(?: not|n't) (?:get in|enter|check in)|nicht (?:rein|hinein)gekommen|"
    r"schlüssel (?:ging|funktionierte) nicht|schluessel (?:ging|funktionierte) nicht|"
    r"lock (?:did not|didn't) work|host cancell?ed|gastgeber hat (?:storniert|abgesagt)",
    re.IGNORECASE,
)
_PRAISE = (
    ("cleanliness", re.compile(r"\bclean\b|sauber|spotless", re.IGNORECASE)),
    ("the location", re.compile(r"\blocation\b|\blage\b|zentral|central location", re.IGNORECASE)),
    ("the host", re.compile(r"great host|superhost|friendly host|netter gastgeber|aufmerksam", re.IGNORECASE)),
    ("check-in", re.compile(r"check-?in|schlüsselübergabe|schluesseluebergabe", re.IGNORECASE)),
)


@dataclass(frozen=True)
class ReviewRead:
    summary: str
    claim: str
    status: str
    strength: str


def _number(raw: str) -> float:
    token = raw.strip().replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", token):
        return float(token.replace(",", "").replace(".", ""))
    return float(token.replace(",", "."))


def _rating_and_count(text: str) -> tuple[float | None, int | None]:
    match = _COMBO.search(text) or _SPLIT.search(text)
    if match:
        return _number(match.group("rating")), int(_number(match.group("count")))
    count_match = _COUNT_ONLY.search(text)
    if count_match:
        return None, int(_number(count_match.group("count")))
    return None, None


def _review_section(text: str) -> str:
    match = _REVIEW_WORD.search(text)
    if not match:
        return ""
    return text[match.start() : match.start() + 8000]


def _concerns(section: str) -> tuple[list[str], str]:
    found: list[str] = []
    strength = "moderate"
    if _OFF_PLATFORM.search(section):
        found.append("a guest was asked to pay outside the platform")
        strength = "strong"
    if _MISMATCH.search(section):
        found.append("a guest wrote that the place did not match the listing")
    if _ACCESS.search(section):
        found.append("a guest wrote that they could not access the place")
    return found, strength


def _praise(section: str) -> list[str]:
    return [label for label, pattern in _PRAISE if pattern.search(section)][:3]


def _fmt_rating(rating: float) -> str:
    return f"{rating:.2f}".rstrip("0").rstrip(".")


def read_reviews(text: str) -> ReviewRead | None:
    """Summarize reviews in uploaded text. Returns None when the text has none."""
    blob = text or ""
    guest_favorite = bool(_GUEST_FAVORITE.search(blob))
    rating, count = _rating_and_count(blob)
    if rating is None and count is None and not guest_favorite:
        return None
    section = _review_section(blob)
    concerns, strength = _concerns(section)
    parts: list[str] = []
    if count is not None and rating is not None:
        parts.append(f"{count} reviews, average {_fmt_rating(rating)}")
    elif count is not None:
        parts.append(f"{count} reviews")
    elif rating is not None:
        parts.append(f"an average rating of {_fmt_rating(rating)}")
    if guest_favorite:
        parts.append("the Guest favorite label")
    if len(parts) == 1:
        detail = parts[0]
    else:
        detail = ", ".join(parts[:-1]) + f", and {parts[-1]}"
    source_note = (
        "StayGuard read that in the file you provided. "
        "It did not open Airbnb, Booking, or Tripadvisor, "
        "so these reviews are not an independent confirmation."
    )
    if concerns:
        claim = (
            f"The uploaded text includes {detail}. Reviews include this complaint: "
            + "; ".join(concerns)
            + ". "
            + source_note
        )
        return ReviewRead(summary=claim, claim=claim, status="RISK_INDICATOR", strength=strength)
    praise = _praise(section)
    mention = ""
    if praise:
        if len(praise) == 1:
            mention = f" Guests mention {praise[0]}."
        else:
            mention = " Guests mention " + ", ".join(praise[:-1]) + f" and {praise[-1]}."
    claim = f"The uploaded text includes {detail}.{mention} {source_note}"
    return ReviewRead(summary=claim, claim=claim, status="INCONCLUSIVE", strength="weak")
