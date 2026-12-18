from stayguard.agent import run_agent
from stayguard.intake import parse_listing_text
from stayguard.reviews import read_reviews
from stayguard.schemas import ListingInput
from stayguard.scoring import score
from stayguard.signals import detect_signals
from stayguard.state import InvestigationState

AIRBNB = """
Guest favorite
Bright loft in Leopoldstadt
4.92 · 86 reviews
Entire rental unit
€142 night
Leopoldstadt, Wien, Österreich
Seestraße 12
Hosted by Anna Berger
100% of recent guests rated the check-in 5 stars.
Weekly discount 15% for stays of 7 nights.

Reviews
The apartment was clean and the location was perfect.
The host was friendly and check-in was easy.
"""


def test_airbnb_rating_and_weekly_discount_are_not_payment_pressure():
    ids = {item.signal_id for item in detect_signals(AIRBNB)}
    assert "full_upfront_payment_with_urgency_discount" not in ids
    assert "payment_irreversible_or_off_platform" not in ids


def test_prose_listing_keeps_name_address_price_and_host():
    facts = parse_listing_text(AIRBNB)
    assert facts.name == "Bright loft in Leopoldstadt"
    assert facts.address == "Seestraße 12"
    assert facts.city == "Wien"
    assert facts.country == "Austria"
    assert facts.price_per_night == 142
    assert facts.currency == "EUR"
    assert facts.host_name == "Anna Berger"


def test_labeled_fields_win_over_prose():
    facts = parse_listing_text("Name: Hotel Sacher Wien\nAddress: Philharmonikerstraße 4\nBright loft in Vienna\n")
    assert facts.name == "Hotel Sacher Wien"
    assert facts.address == "Philharmonikerstraße 4"


def test_reviews_are_read_from_uploaded_text():
    found = read_reviews(AIRBNB)
    assert found is not None
    assert found.status == "INCONCLUSIVE"
    assert "86 reviews" in found.claim
    assert "4.92" in found.claim
    assert "Guest favorite" in found.claim
    assert "cleanliness" in found.claim
    assert "not an independent confirmation" in found.claim


def test_review_complaint_about_off_platform_payment_is_an_indicator():
    text = (
        "4.1 · 12 reviews\n\nReviews\n"
        "The host asked me to pay by bank transfer outside Airbnb."
    )
    found = read_reviews(text)
    assert found is not None
    assert found.status == "RISK_INDICATOR"
    assert found.strength == "strong"
    assert "outside the platform" in found.claim


def test_airbnb_pdf_text_is_not_elevated_and_records_the_reviews():
    state = InvestigationState()
    list(run_agent(ListingInput(text=AIRBNB), state))
    assert score(state.ledger) == "INSUFFICIENT_EVIDENCE"
    reviews = [row for row in state.ledger if row.kind == "review_pattern"]
    assert len(reviews) == 1
    assert reviews[0].status == "INCONCLUSIVE"
    assert state.facts is not None
    assert state.facts.address == "Seestraße 12"
    assert not any(row.kind == "payment_request" and row.status == "RISK_INDICATOR" for row in state.ledger)
