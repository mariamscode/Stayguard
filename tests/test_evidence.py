from stayguard.schemas import Report
from stayguard.security import sanitize_text
from stayguard.state import InvestigationState
from stayguard.tools.evidence import record_evidence
from stayguard.report import build_report


def test_unseen_url_is_rejected():
    state = InvestigationState()
    result = record_evidence(
        state,
        kind="other",
        status="RISK_INDICATOR",
        claim="A page disagreed with the listing.",
        source_urls=["https://example.com/listing"],
        strength="strong",
    )
    assert result["ok"] is False
    assert state.ledger == []


def test_missing_requires_a_reason():
    state = InvestigationState()
    result = record_evidence(
        state,
        kind="address_check",
        status="MISSING",
        claim="The address was not checked.",
        source_urls=[],
        strength="weak",
    )
    assert result["ok"] is False


def test_image_risk_requires_context():
    state = InvestigationState()
    state.add_seen(["https://example.com/photo"])
    result = record_evidence(
        state,
        kind="image_reuse",
        status="RISK_INDICATOR",
        claim="The photo appears elsewhere.",
        source_urls=["https://example.com/photo"],
        strength="strong",
        match_context="UNCLEAR",
    )
    assert result["ok"] is False


def test_seen_url_is_accepted_and_accusation_is_removed():
    state = InvestigationState()
    state.add_seen(["https://www.example.com/photo/"])
    result = record_evidence(
        state,
        kind="other",
        status="RISK_INDICATOR",
        claim="This is a scam listing.",
        source_urls=["https://www.example.com/photo"],
        strength="moderate",
    )
    assert result["ok"] is True
    assert "scam" not in state.ledger[0].claim.lower()
    assert sanitize_text("betrug") == "risk indicator"


def test_report_drops_unknown_ids_and_overwrites_level():
    state = InvestigationState()
    state.add_seen(["https://example.com/a"])
    record_evidence(
        state,
        kind="address_check",
        status="VERIFIED",
        claim="The address resolves.",
        source_urls=["https://example.com/a"],
        strength="strong",
    )
    draft = Report(
        risk_level="HIGH_CONCERN",
        summary="A scam summary without the disclaimer.",
        verified=["ev_999 says something"],
        risk_indicators=[],
        missing=[],
        inconclusive=[],
        evidence_ids=["ev_1", "ev_999"],
    )
    report = build_report(state, "LOW_CONCERN", draft)
    assert report.risk_level == "LOW_CONCERN"
    assert report.evidence_ids == ["ev_1"]
    assert "scam" not in report.summary.lower()
    assert "Indicators, not proof" in report.summary
