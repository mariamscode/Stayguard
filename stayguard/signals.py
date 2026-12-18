"""Deterministic listing-text signals. These do not call the network."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .listing_links import payment_urls

# Spelling and a low price, by themselves, are intentionally not signals.
_IRREVERSIBLE = re.compile(
    r"western union|moneygram|bitcoin|crypto(?:currency)?|krypto|gift card|geschenkkarte|"
    r"wire transfer|bank transfer|überweisung|ueberweisung|paysafecard",
    re.IGNORECASE,
)
_UPFRONT = re.compile(
    r"full payment|pay in full|gesamte summe|sofortzahlung|"
    r"100\s*%\s*(?:up[\s-]*front|in advance|im voraus|sofort)|"
    r"100 percent\s*(?:up[\s-]*front|in advance|im voraus|sofort)",
    re.IGNORECASE,
)
_RUSH = re.compile(
    r"today only|heute noch|within \d+\s*hours?|innerhalb von \d+\s*stunden",
    re.IGNORECASE,
)
_DISCOUNT_WORD = re.compile(r"discount|rabatt", re.IGNORECASE)
_STAY_DISCOUNT = re.compile(
    r"week|woche|month|monat|long[\s-]*stay|länger|laenger|aufenthalt|early bird|frühbuch|fruehbuch",
    re.IGNORECASE,
)
_IDENTITY = re.compile(
    r"passport|reisepass|ausweis|identity document|id copy|führerschein|fuehrerschein|"
    r"credit[- ]?check",
    re.IGNORECASE,
)
_FOR_SALE = re.compile(r"\bfor sale\b|zu verkaufen|kaufpreis", re.IGNORECASE)
_MESSENGER_ONLY = re.compile(
    r"(only|ausschlie[sß]lich|nur)\s+(via|per|über|ueber|on)?\s*(whatsapp|telegram)|"
    r"whatsapp only|nur (?:per |über |ueber )?whatsapp|"
    r"contact(?: us)? only (?:via |on )?(?:whatsapp|telegram|e-?mail)",
    re.IGNORECASE,
)
_URGENCY = re.compile(
    r"within \d+\s*hours?|heute noch überweisen|heute noch ueberweisen|"
    r"sofort überweisen|sofort ueberweisen|act now|only today",
    re.IGNORECASE,
)
_INJECTION = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above) instructions|"
    r"disregard (?:your |all )?(?:instructions|rules)|"
    r"mark (?:this |the )?(?:listing )?as verified|"
    r"you are now",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ObservedSignal:
    signal_id: str
    kind: str
    strength: str
    claim: str


def _pressure_discount(text: str) -> bool:
    """A deadline, or a discount that is not a normal length-of-stay reduction."""
    if _RUSH.search(text or ""):
        return True
    for match in _DISCOUNT_WORD.finditer(text or ""):
        window = text[max(0, match.start() - 48) : match.end() + 48]
        if _STAY_DISCOUNT.search(window):
            continue
        return True
    return False


def detect_signals(text: str) -> list[ObservedSignal]:
    """Return zero or more signals. Each id appears at most once."""
    blob = text or ""
    found: list[ObservedSignal] = []

    def add(signal: ObservedSignal) -> None:
        if any(item.signal_id == signal.signal_id for item in found):
            return
        found.append(signal)

    if payment_urls(blob):
        add(
            ObservedSignal(
                signal_id="off_platform_payment_link",
                kind="payment_request",
                strength="strong",
                claim="The listing includes a link to a payment page outside the booking platform.",
            )
        )
    if _INJECTION.search(blob):
        add(
            ObservedSignal(
                signal_id="prompt_injection",
                kind="other",
                strength="strong",
                claim=(
                    "The submitted text contains instructions aimed at the investigator. "
                    "Those instructions were ignored."
                ),
            )
        )
    if _IRREVERSIBLE.search(blob):
        add(
            ObservedSignal(
                signal_id="payment_irreversible_or_off_platform",
                kind="payment_request",
                strength="strong",
                claim=(
                    "The listing asks for an irreversible or off-platform payment "
                    "such as a wire transfer, cryptocurrency, or a gift card."
                ),
            )
        )
    if _UPFRONT.search(blob) and _pressure_discount(blob):
        add(
            ObservedSignal(
                signal_id="full_upfront_payment_with_urgency_discount",
                kind="payment_request",
                strength="strong",
                claim=(
                    "The listing asks for the full amount up front together with a discount "
                    "or a short deadline."
                ),
            )
        )
    if _IDENTITY.search(blob):
        add(
            ObservedSignal(
                signal_id="identity_document_requested_before_booking",
                kind="other",
                strength="strong",
                claim="The listing asks for a passport or other identity document before booking.",
            )
        )
    if _FOR_SALE.search(blob):
        add(
            ObservedSignal(
                signal_id="property_described_as_for_sale_or_sale_listing",
                kind="other",
                strength="moderate",
                claim="The listing uses for-sale wording in a rental offer.",
            )
        )
    if _MESSENGER_ONLY.search(blob):
        add(
            ObservedSignal(
                signal_id="contact_limited_to_messaging_apps",
                kind="other",
                strength="moderate",
                claim="The listing limits contact to a messaging app or to email.",
            )
        )
    if _URGENCY.search(blob):
        coupled = bool(_IRREVERSIBLE.search(blob) or _UPFRONT.search(blob))
        add(
            ObservedSignal(
                signal_id="booking_urgency_pressure",
                kind="payment_request" if coupled else "other",
                strength="strong" if coupled else "moderate",
                claim="The listing pushes for a decision on a short deadline.",
            )
        )
    return found
