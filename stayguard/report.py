"""Build the final Report from the ledger. Python sets risk_level."""
from __future__ import annotations

from xai_sdk.chat import user

from .llm import create_chat, parse_with_retry
from .prompts import REPORT_PROMPT
from .schemas import DISCLAIMER, Report, RiskLevel
from .security import contains_forbidden_words, redact_forbidden_words
from .state import InvestigationState


def _clean_list(values: list[str]) -> list[str]:
    cleaned = []
    for value in values:
        text = redact_forbidden_words(value).strip()
        if text:
            cleaned.append(text)
    return cleaned


def _default_next_steps(risk_level: RiskLevel) -> list[str]:
    """Traveler actions when the model leaves next_steps empty."""
    if risk_level == "LOW_CONCERN":
        return [
            "Confirm the stay on the official website or the booking platform.",
            "Pay only through the platform or the property's own checkout.",
        ]
    if risk_level in {"ELEVATED", "HIGH_CONCERN"}:
        return [
            "Open the cited source pages and compare the photos yourself.",
            "Contact the property through a channel you looked up independently.",
            "Do not pay off-platform before the stay is confirmed.",
        ]
    return [
        "Ask the host for the full address, official website and more photos.",
        "Compare the listing with the booking platform before paying.",
    ]


def fallback_report(state: InvestigationState, risk_level: RiskLevel) -> Report:
    """Deterministic report used when the model cannot write one."""
    verified, risks, missing, inconclusive = [], [], [], []
    for item in state.ledger:
        line = f"{item.id}: {item.claim}"
        if item.status == "VERIFIED":
            verified.append(line)
        elif item.status == "RISK_INDICATOR":
            risks.append(line)
        elif item.status == "MISSING":
            missing.append(line)
        else:
            inconclusive.append(line)
    summary = (
        "The investigation finished with the evidence collected so far. "
        "The risk level was computed from that ledger."
    )
    if not state.ledger:
        summary = "No evidence rows were recorded, so the result is not enough evidence."
    return Report(
        risk_level=risk_level,
        summary=summary,
        verified=verified,
        risk_indicators=risks,
        missing=missing,
        inconclusive=inconclusive,
        evidence_ids=[item.id for item in state.ledger],
        next_steps=[
            "Compare the listing with the property website or the booking platform.",
            "Do not pay off-platform before you have confirmed the stay.",
        ],
        limitations=[
            DISCLAIMER,
            "Absence of a search hit is not proof that a place does not exist.",
        ],
    )


def _sanitize(report: Report, state: InvestigationState, risk_level: RiskLevel) -> Report:
    known = {item.id for item in state.ledger}
    report.risk_level = risk_level
    report.evidence_ids = [eid for eid in report.evidence_ids if eid in known]
    if not report.evidence_ids:
        report.evidence_ids = [item.id for item in state.ledger]
    report.summary = redact_forbidden_words(report.summary)
    report.verified = _clean_list(report.verified)
    report.risk_indicators = _clean_list(report.risk_indicators)
    report.missing = _clean_list(report.missing)
    report.inconclusive = _clean_list(report.inconclusive)
    report.next_steps = _clean_list(report.next_steps)
    if not report.next_steps:
        report.next_steps = _default_next_steps(risk_level)
    report.limitations = _clean_list(report.limitations)
    if DISCLAIMER not in report.limitations:
        report.limitations.append(DISCLAIMER)
    if contains_forbidden_words(report.summary):
        report.summary = redact_forbidden_words(report.summary)
    return report


def build_report(state: InvestigationState, risk_level: RiskLevel) -> Report:
    """Create a report that cites ledger evidence ids only. Python sets risk_level."""
    ledger_json = [item.model_dump() for item in state.ledger]
    try:
        chat = create_chat()
        chat.append(
            user(REPORT_PROMPT + "\nLEDGER:\n" + str(ledger_json) + f"\nPYTHON_RISK_LEVEL={risk_level}")
        )
        _raw, parsed = parse_with_retry(chat, Report)
        return _sanitize(parsed, state, risk_level)
    except Exception:
        return fallback_report(state, risk_level)
