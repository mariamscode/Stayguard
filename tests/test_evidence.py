"""Provenance and forbidden-word checks for record_evidence."""
from stayguard.report import _default_next_steps, fallback_report
from stayguard.schemas import Evidence
from stayguard.security import contains_forbidden_words, redact_forbidden_words
from stayguard.state import InvestigationState
from stayguard.tools.evidence import record_evidence


def test_rejects_unseen_url():
    state = InvestigationState()
    result = record_evidence(
        state,
        kind="name_cross_check",
        status="VERIFIED",
        claim="The name appears on an independent page.",
        source_urls=["https://example.com/not-seen"],
        strength="moderate",
    )
    assert result["ok"] is False
    assert state.ledger == []


def test_accepts_seen_url():
    state = InvestigationState()
    state.add_seen(["https://example.com/seen"])
    result = record_evidence(
        state,
        kind="name_cross_check",
        status="VERIFIED",
        claim="The name appears on an independent page.",
        source_urls=["https://example.com/seen"],
        strength="moderate",
    )
    assert result["ok"] is True
    assert state.ledger[0].id == "ev_1"


def test_rejects_forbidden_verdict_word():
    state = InvestigationState()
    state.add_seen(["https://example.com/seen"])
    result = record_evidence(
        state,
        kind="other",
        status="RISK_INDICATOR",
        claim="This listing is a scam.",
        source_urls=["https://example.com/seen"],
        strength="strong",
    )
    assert result["ok"] is False


def test_accepts_short_kind_alias():
    state = InvestigationState()
    state.add_seen(["https://example.com/seen"])
    result = record_evidence(
        state,
        kind="address",
        status="VERIFIED",
        claim="The address appears on an independent page.",
        source_urls=["https://example.com/seen"],
        strength="moderate",
    )
    assert result["ok"] is True
    assert state.ledger[0].kind == "address_check"


def test_image_risk_needs_different_property():
    state = InvestigationState()
    state.add_seen(["https://example.com/seen"])
    result = record_evidence(
        state,
        kind="image_reuse",
        status="RISK_INDICATOR",
        claim="The same photo appears on another page.",
        source_urls=["https://example.com/seen"],
        strength="strong",
        match_context="SAME_PROPERTY",
    )
    assert result["ok"] is False


def test_high_concern_report_has_traveler_next_steps():
    steps = _default_next_steps("HIGH_CONCERN")
    assert steps
    assert any("pay" in step.lower() for step in steps)


def test_fallback_report_drops_no_ids_and_redacts():
    state = InvestigationState()
    state.ledger.append(
        Evidence(
            id="ev_1",
            kind="other",
            status="MISSING",
            claim="The official page could not be read.",
            source_urls=[],
            strength="weak",
        )
    )
    report = fallback_report(state, "INSUFFICIENT_EVIDENCE")
    assert report.evidence_ids == ["ev_1"]
    assert contains_forbidden_words("this is fraud")
    assert "fraud" not in redact_forbidden_words("this is fraud")
