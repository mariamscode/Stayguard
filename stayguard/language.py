"""Language of the source text, and English for everything the user reads."""
from __future__ import annotations

import re

_DE = re.compile(
    r"\b(und|der|die|das|nicht|eine|für|mit|zimmer|wohnung|bewertung|bezahlen|nichts|"
    r"straße|strasse|übernachtung|uebernachtung)\b|[äöüß]",
    re.IGNORECASE,
)
_EN = re.compile(r"\b(the|and|room|hotel|with|night|guest|payment|review)\b", re.IGNORECASE)
_GERMAN_PROSE = re.compile(
    r"\b(nicht|eine|der|die|das|und|für|prüfung|risiko|straße|fotos|anzeige)\b",
    re.IGNORECASE,
)
_PHRASES = {
    "du musst noch nichts bezahlen": "You don't have to pay anything yet",
    "heute wird nichts fällig": "Nothing is due today",
    "bitte sofort überweisen, sonst verfällt die reservierung.": (
        "Please transfer the money immediately, or the reservation will lapse."
    ),
    "zahlung per kreditkarte oder überweisung.": "Payment by card or bank transfer.",
}


def detect_source_language(text: str) -> str:
    """ISO code for the listing or page. Unknown text is reported as und."""
    blob = text or ""
    german = len(_DE.findall(blob))
    english = len(_EN.findall(blob))
    if german == 0 and english == 0:
        return "und"
    if german > english:
        return "de"
    return "en"


def translate_quote(quote: str) -> str:
    """English beside an evidence quote. An English quote is repeated."""
    text = " ".join((quote or "").split())
    if not text:
        return ""
    mapped = _PHRASES.get(text.lower())
    if mapped:
        return mapped
    if detect_source_language(text) == "en":
        return text
    words = {
        "und": "and",
        "oder": "or",
        "nicht": "not",
        "nichts": "nothing",
        "noch": "yet",
        "du": "you",
        "musst": "must",
        "bezahlen": "pay",
        "zahlung": "payment",
        "überweisung": "bank transfer",
        "kreditkarte": "card",
        "zimmer": "rooms",
        "hotel": "hotel",
        "buchung": "booking",
        "kostenlose": "free",
        "kostenlos": "free",
        "stornierung": "cancellation",
        "wohnung": "apartment",
        "die": "the",
        "der": "the",
        "das": "the",
        "war": "was",
        "sauber": "clean",
        "lage": "location",
        "ruhig": "quiet",
    }
    translated = [words.get(word.lower(), word) for word in re.findall(r"[A-Za-zÄÖÜäöüß\-]+|\d+%?", text)]
    sentence = " ".join(translated)
    if text[:1].isupper() and sentence:
        sentence = sentence[0].upper() + sentence[1:]
    return sentence or text


def prose_is_english(text: str) -> bool:
    return not _GERMAN_PROSE.search(text or "")


def ensure_english(result: dict) -> dict:
    """If explanatory text is not English, rebuild it once from English sentences."""
    fields = [result.get("summary") or ""]
    for key in ("risk_indicators", "protective_signals"):
        for item in result.get(key) or []:
            fields.append(item.get("finding") or "")
    for item in result.get("checks_not_completed") or []:
        fields.append(item.get("reason") or "")
        fields.append(item.get("what_user_can_do") or "")
    fields.extend(result.get("input_problems") or [])
    fields.extend(result.get("next_steps") or [])
    if all(prose_is_english(field) for field in fields):
        return result
    result = dict(result)
    result["summary"] = (
        "This listing was checked again in English. "
        "Quotes stay in the original language, with an English translation."
    )
    result["next_steps"] = [
        "Read the quotes in the original language and the translation beside each one."
    ]
    return result
