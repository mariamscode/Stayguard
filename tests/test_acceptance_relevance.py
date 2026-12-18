"""Acceptance checks for English output, site relevance, and a mismatched website."""
from stayguard.agent import run_agent
from stayguard.assess import assess_listing
from stayguard.extract import extract_listing
from stayguard.language import prose_is_english
from stayguard.schemas import ListingInput
from stayguard.site_relevance import NOT_ASSESSED_MESSAGE, classify_site
from stayguard.state import InvestigationState

GRACE = """
Gäste-Favorit
Place of Grace
4.9 · 40 Bewertungen
Gesamte Wohnung
Prag, Tschechien
Du musst noch nichts bezahlen
Kostenlose Stornierung
Bewertungen
Die Wohnung war sauber und die Lage war ruhig.
"""


def _final(text: str, url: str = ""):
    events = list(run_agent(ListingInput(text=text, optional_url=url), InvestigationState()))
    return events[-1].payload


def test_german_listing_without_a_website_stays_english_and_not_high():
    payload = _final(GRACE)
    assessment = payload["assessment"]
    assert assessment["risk"] != "high"
    assert assessment["source_language"] == "de"
    assert prose_is_english(assessment["summary"])
    quotes = [item for item in assessment["protective_signals"] if "bezahlen" in (item.get("quote") or "").lower()]
    assert quotes
    assert quotes[0]["translation"] == "You don't have to pay anything yet"
    assert payload["extraction"]["address"]["city"] == "Prague"


def test_see_villa_alone_is_an_accommodation_provider():
    payload = _final("", "https://www.see-villa.eu/")
    relevance = payload["assessment"]["site_relevance"]
    assert relevance["category"] == "accommodation_provider"
    assert relevance["offers_overnight_stays"] is True
    assert payload["page_facts"]
    assert payload["assessment"]["risk"] != "not_assessed"
    assert prose_is_english(payload["assessment"]["summary"])


def test_listing_and_different_website_is_an_input_mismatch():
    payload = _final(GRACE, "https://www.see-villa.eu/")
    assessment = payload["assessment"]
    assert any("different property" in item for item in assessment["input_problems"])
    assert "Place of Grace" in assessment["input_problems"][0]
    assert "Prague" in assessment["input_problems"][0]
    assert not any("different property" in item["finding"] for item in assessment["risk_indicators"])
    assert assessment["risk"] != "high"


def test_unrelated_website_is_not_assessed():
    page = (
        "Welcome to Northwind Software. Our products include a billing platform. "
        "Add to cart. Pricing plans start at 20 dollars a month."
    )
    verdict = classify_site(page, ["https://northwind.example/pricing"])
    assert verdict["category"] == "unrelated"
    result = assess_listing(extract_listing(page), [], site_relevance=verdict, source_text=page)
    assert result["risk"] == "not_assessed"
    assert result["summary"] == NOT_ASSESSED_MESSAGE
    assert result["risk_indicators"] == []


def test_parked_domain_is_not_assessed_unless_the_listing_points_to_it():
    page = "This domain is for sale. Buy this domain. The page is under construction."
    verdict = classify_site(page, [])
    assert verdict["category"] == "parked_or_empty"
    alone = dict(verdict, listed_by_host=False)
    result = assess_listing(extract_listing(page), [], site_relevance=alone, source_text=page)
    assert result["risk"] == "not_assessed"
    assert NOT_ASSESSED_MESSAGE in result["summary"]
    pointed = dict(verdict, listed_by_host=True)
    raised = assess_listing(extract_listing("Name: Empty House\nWebsite: https://parked.example"), [], site_relevance=pointed)
    assert raised["risk"] == "medium"
    assert raised["risk_indicators"]
    assert raised["risk_indicators"][0]["weight"] == "medium"


def test_low_confidence_home_page_can_be_classified_again():
    unclear = classify_site("Welcome to our hotel.", [])
    assert unclear["confidence"] == "low"
    clarified = classify_site(
        "Welcome to our hotel.\nRooms for the night. Check-in at 15:00. Breakfast is included.",
        ["https://stay.example/rooms", "https://stay.example/about"],
    )
    assert clarified["category"] == "accommodation_provider"
    assert clarified["confidence"] != "low"
