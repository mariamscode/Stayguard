"""Build the final Report from the ledger. Python overwrites risk_level."""
from __future__ import annotations

import re

from .schemas import DISCLAIMER, Report, RiskLevel
from .security import sanitize_text
from .state import InvestigationState


def _lines_for(state: InvestigationState, status: str) -> list[str]:
    return [row.claim for row in state.ledger if row.status == status]


def _keep_known(lines: list[str], known: set[str]) -> list[str]:
    kept: list[str] = []
    for line in lines:
        cited = re.findall(r"\bev_\d+\b", line)
        if cited and any(item not in known for item in cited):
            continue
        cleaned = sanitize_text(line).strip()
        if cleaned:
            kept.append(cleaned)
    return kept


def _summary(state: InvestigationState, risk_level: RiskLevel) -> str:
    checked = sorted({row.kind for row in state.ledger})
    kind_text = ", ".join(checked) if checked else "no completed checks"
    return (
        f"StayGuard checked {kind_text}. "
        f"The deterministic assessment is {risk_level}. "
        "Review the cited public sources before paying or sharing documents."
    )


def build_report(
    state: InvestigationState,
    risk_level: RiskLevel,
    draft: Report | None = None,
) -> Report:
    """Cite ledger ids only, strip accusation words, and always keep the disclaimer."""
    known = {row.id for row in state.ledger}
    if draft is None:
        verified = _lines_for(state, "VERIFIED")
        risk_indicators = _lines_for(state, "RISK_INDICATOR")
        missing = _lines_for(state, "MISSING")
        inconclusive = _lines_for(state, "INCONCLUSIVE")
        evidence_ids = [row.id for row in state.ledger]
        summary = _summary(state, risk_level)
    else:
        verified = _keep_known(draft.verified, known) or _lines_for(state, "VERIFIED")
        risk_indicators = _keep_known(draft.risk_indicators, known) or _lines_for(state, "RISK_INDICATOR")
        missing = _keep_known(draft.missing, known) or _lines_for(state, "MISSING")
        inconclusive = _keep_known(draft.inconclusive, known) or _lines_for(state, "INCONCLUSIVE")
        evidence_ids = [item for item in draft.evidence_ids if item in known]
        if not evidence_ids:
            evidence_ids = [row.id for row in state.ledger]
        summary = sanitize_text(draft.summary).strip() or _summary(state, risk_level)

    summary = sanitize_text(summary).strip()
    note = sanitize_text(str(state.extra.get("review_note") or "")).strip()
    if note and note not in summary:
        summary = f"{note} {summary}".strip()
    if DISCLAIMER not in summary:
        summary = f"{summary} {DISCLAIMER}".strip()

    limitations = [
        "At most two images are searched per run.",
        "Phone numbers are checked for format, number type, and country. StayGuard does not place a call.",
        "Photo GPS is checked only when the file still contains it. Booking and Airbnb pages are not opened.",
        "Besides the page you give, at most two other pages on that same website are read.",
        "A low price or spelling mistakes are not treated as indicators on their own.",
        "Reviews are read from the text or PDF you upload. They are not confirmed by opening Airbnb.",
    ]
    if state.cache_mode:
        limitations.append("This run replayed saved tool results.")
    next_steps = [
        "Compare the offer with the property's official website before sending money.",
        "Prefer a payment method you can dispute.",
        "If a photo is also published for a different property, ask for a live view of the unit.",
    ]
    return Report(
        risk_level=risk_level,
        summary=summary,
        verified=[sanitize_text(item) for item in verified],
        risk_indicators=[sanitize_text(item) for item in risk_indicators],
        missing=[sanitize_text(item) for item in missing],
        inconclusive=[sanitize_text(item) for item in inconclusive],
        evidence_ids=evidence_ids,
        next_steps=[sanitize_text(item) for item in next_steps],
        limitations=[sanitize_text(item) for item in limitations],
    )
