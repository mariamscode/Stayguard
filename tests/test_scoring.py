from stayguard.schemas import Evidence
from stayguard.scoring import score


def _row(status, strength="strong", domain="https://example.com/a", kind="other"):
    return Evidence(
        id="ev",
        kind=kind,
        status=status,
        claim="A neutral finding.",
        source_urls=[domain],
        strength=strength,
    )


def test_two_strong_risks_are_high():
    assert score([_row("RISK_INDICATOR"), _row("RISK_INDICATOR", domain="https://other.test/a")]) == "HIGH_CONCERN"


def test_contradiction_caps_high_at_elevated():
    ledger = [
        _row("RISK_INDICATOR"),
        _row("RISK_INDICATOR", domain="https://other.test/a"),
        _row("VERIFIED", domain="https://maps.example/a"),
    ]
    assert score(ledger) == "ELEVATED"


def test_one_strong_is_elevated():
    assert score([_row("RISK_INDICATOR")]) == "ELEVATED"


def test_two_moderate_are_elevated():
    ledger = [
        _row("RISK_INDICATOR", strength="moderate"),
        _row("RISK_INDICATOR", strength="moderate", domain="https://other.test/a"),
    ]
    assert score(ledger) == "ELEVATED"


def test_one_moderate_is_insufficient():
    assert score([_row("RISK_INDICATOR", strength="moderate")]) == "INSUFFICIENT_EVIDENCE"


def test_two_verified_domains_are_low():
    ledger = [
        _row("VERIFIED", domain="https://www.hotel.example/a"),
        _row("VERIFIED", domain="https://hotel.example/other"),
        _row("VERIFIED", domain="https://nominatim.openstreetmap.org/search"),
    ]
    assert score(ledger) == "LOW_CONCERN"


def test_one_verified_domain_is_insufficient():
    ledger = [
        _row("VERIFIED", domain="https://www.hotel.example/a"),
        _row("VERIFIED", domain="https://hotel.example/other"),
    ]
    assert score(ledger) == "INSUFFICIENT_EVIDENCE"


def test_missing_only_is_insufficient():
    assert score([_row("MISSING", strength="weak", domain="")]) == "INSUFFICIENT_EVIDENCE"


def test_listing_origin_does_not_count_as_a_domain():
    ledger = [
        _row("VERIFIED", domain="stayguard://listing"),
        _row("VERIFIED", domain="https://hotel.example/a"),
    ]
    assert score(ledger) == "INSUFFICIENT_EVIDENCE"
