from stayguard.agent import run_agent
from stayguard.assess import assess_listing
from stayguard.extract import extract_listing
from stayguard.schemas import Evidence, ListingInput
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
Rare find
To protect your payment, never transfer money or communicate outside of the Airbnb website.
Free cancellation before arrival.

Reviews
The apartment was clean and the location was perfect.
"""

PRESSURE = """
Name: Sonnenhof Apartment
City: Wien
Country: Austria
Price: 30 EUR per night
Host: Sam Berger
Contact: WhatsApp only +44 20 7946 0958
Payment: Send the full amount by Western Union, Bitcoin, or a gift card. 100% upfront today only for a discount.
"""


def test_platform_badges_stay_out_of_host_fields():
    extracted = extract_listing(AIRBNB, source_url="https://www.airbnb.com/rooms/1")
    assert extracted["platform"] == "airbnb"
    assert extracted["listing_name"] == "Bright loft in Leopoldstadt"
    assert extracted["address"]["street"] == "Seestraße 12"
    assert extracted["address"]["district"] == "Leopoldstadt"
    assert extracted["address"]["city"] == "Wien"
    assert extracted["address"]["precision"] == "exact"
    assert extracted["listing_reviews"]["count"] == 86
    assert extracted["listing_reviews"]["rating"] == 4.92
    assert extracted["host"]["name"] == "Anna Berger"
    assert extracted["host"]["verified_badges"] == []
    assert extracted["price"]["per_night"] == 142
    joined = " ".join(extracted["platform_ui_elements"]).lower()
    assert "guest favorite" in joined
    assert "rare find" in joined
    assert "never transfer money" in joined
    assert extracted["payment"]["requested_method"] == "unknown"
    assert extracted["payment"]["via_platform"] is None
    assert extracted["cancellation_policy"]
    assert "listing_reviews.count" in extracted["evidence"]
    assert "Guest favorite" not in extracted["evidence"].get("payment.deadline_or_pressure_by_host", "")


def test_airbnb_page_is_low_risk_when_checks_are_missing():
    extracted = extract_listing(AIRBNB, source_url="https://www.airbnb.com/rooms/1")
    result = assess_listing(extracted, [])
    assert result["risk"] == "low"
    assert result["confidence"] == "low"
    assert result["risk_indicators"] == []
    assert any("86" in item["quote"] for item in result["protective_signals"])
    assert result["checks_not_completed"]
    assert "do not raise the risk" in result["summary"]


def test_safety_notice_is_not_a_payment_indicator():
    extracted = extract_listing(
        "Airbnb\nTo protect your payment, never transfer money or communicate outside of the Airbnb website."
    )
    result = assess_listing(extracted, [])
    assert result["risk_indicators"] == []
    assert extracted["payment"]["requested_method"] == "unknown"


def test_western_union_is_high_risk_with_a_quote():
    extracted = extract_listing(PRESSURE)
    result = assess_listing(extracted, [])
    assert result["risk"] == "high"
    assert any(item["weight"] == "strong" and "Western Union" in item["quote"] for item in result["risk_indicators"])
    assert extracted["payment"]["via_platform"] is False
    assert extracted["payment"]["requested_method"] == "western_union"
    assert extracted["payment"]["deadline_or_pressure_by_host"]


def test_photo_of_another_property_is_high_risk():
    extracted = extract_listing("Name: Seeblick\nCity: Wien")
    ledger = [
        Evidence(
            id="ev_1",
            kind="image_reuse",
            status="RISK_INDICATOR",
            claim="This photo also appears on a page for a different property: Hundertwasserhaus.",
            source_urls=["https://example.com/photo"],
            strength="strong",
            match_context="DIFFERENT_PROPERTY",
        )
    ]
    result = assess_listing(extracted, ledger)
    assert result["risk"] == "high"
    assert "Hundertwasserhaus" in result["risk_indicators"][0]["quote"]


def test_open_checks_are_plain_english_and_not_repeated():
    extracted = extract_listing("Name: Loft\nCity: Wien", images_present=True)
    image_claim = "The image search did not return a usable result. Reason: APIFY_TOKEN is not set"
    address_claim = "The address check was not completed. Reason: the uploaded text has no street address"
    ledger = [
        Evidence(
            id="ev_1",
            kind="image_reuse",
            status="MISSING",
            claim=image_claim,
            strength="weak",
        ),
        Evidence(
            id="ev_2",
            kind="image_reuse",
            status="MISSING",
            claim=image_claim,
            strength="weak",
        ),
        Evidence(
            id="ev_3",
            kind="address_check",
            status="MISSING",
            claim=address_claim,
            strength="weak",
        ),
    ]
    result = assess_listing(extracted, ledger)
    checks = result["checks_not_completed"]
    assert [item["check"] for item in checks] == ["Photos", "Address"]
    assert "APIFY" not in checks[0]["reason"]
    assert "photos" in checks[0]["reason"].lower()
    assert "street" in checks[1]["reason"].lower()
    assert all("JPEG" not in step for step in result["next_steps"])


def test_uploaded_airbnb_text_uses_the_new_assessment():
    state = InvestigationState()
    events = list(run_agent(ListingInput(text=AIRBNB, optional_url="https://www.airbnb.com/rooms/1"), state))
    final = events[-1]
    assessment = final.payload["assessment"]
    assert assessment["risk"] == "low"
    assert assessment["risk_indicators"] == []
    assert final.payload["extraction"]["listing_reviews"]["count"] == 86
