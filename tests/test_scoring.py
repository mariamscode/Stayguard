"""Scoring branches from the research rule table."""
from stayguard.schemas import Evidence
from stayguard.scoring import score


def _ev(**kwargs) -> Evidence:
    base = dict(
        id="ev_1",
        kind="name_cross_check",
        status="VERIFIED",
        claim="Name found on an independent page.",
        source_urls=["https://example.com/a"],
        strength="moderate",
    )
    base.update(kwargs)
    return Evidence(**base)


def test_empty_ledger_is_insufficient():
    assert score([]) == "INSUFFICIENT_EVIDENCE"


def test_two_verified_independent_sources_low_concern():
    ledger = [
        _ev(id="ev_1", source_urls=["https://sacher.com/vienna"]),
        _ev(id="ev_2", kind="address_check", source_urls=["https://www.openstreetmap.org/way/1"]),
    ]
    assert score(ledger) == "LOW_CONCERN"


def test_one_strong_indicator_is_elevated():
    ledger = [
        _ev(
            status="RISK_INDICATOR",
            kind="image_reuse",
            strength="strong",
            match_context="DIFFERENT_PROPERTY",
            source_urls=["https://commons.wikimedia.org/wiki/File:Example.jpg"],
        )
    ]
    assert score(ledger) == "ELEVATED"


def test_two_strong_indicators_are_high_concern():
    ledger = [
        _ev(
            id="ev_1",
            status="RISK_INDICATOR",
            kind="image_reuse",
            strength="strong",
            match_context="DIFFERENT_PROPERTY",
            source_urls=["https://commons.wikimedia.org/wiki/File:A.jpg"],
        ),
        _ev(
            id="ev_2",
            status="RISK_INDICATOR",
            kind="payment_request",
            strength="strong",
            source_urls=["https://example.org/pay"],
        ),
    ]
    assert score(ledger) == "HIGH_CONCERN"


def test_contradiction_caps_high_at_elevated():
    ledger = [
        _ev(id="ev_1", kind="address_check", status="VERIFIED", source_urls=["https://www.openstreetmap.org/way/1"]),
        _ev(
            id="ev_2",
            kind="address_check",
            status="RISK_INDICATOR",
            strength="strong",
            source_urls=["https://example.net/other"],
        ),
        _ev(
            id="ev_3",
            kind="image_reuse",
            status="RISK_INDICATOR",
            strength="strong",
            match_context="DIFFERENT_PROPERTY",
            source_urls=["https://commons.wikimedia.org/wiki/File:B.jpg"],
        ),
    ]
    assert score(ledger) == "ELEVATED"
