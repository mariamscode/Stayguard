"""Shared data contract. FROZEN after step 1 – change only after team agreement.

Every tool returns ToolResult.model_dump(). The agent yields Event objects. The UI renders Events.
See docs/research/03_MVP_AND_ARCHITECTURE.md §7–§8.
"""
from __future__ import annotations

import time
from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["VERIFIED", "RISK_INDICATOR", "MISSING", "INCONCLUSIVE"]
Strength = Literal["weak", "moderate", "strong"]
EvidenceKind = Literal[
    "image_reuse",
    "address_check",
    "name_cross_check",
    "official_site_match",
    "price_plausibility",
    "payment_request",
    "review_pattern",
    "social_mentions",
    "contradiction",
    "other",
]
MatchContext = Literal[
    "SAME_PROPERTY", "DIFFERENT_PROPERTY", "STOCK_OR_GENERIC", "UNCLEAR", "NOT_APPLICABLE"
]
RiskLevel = Literal["LOW_CONCERN", "ELEVATED", "HIGH_CONCERN", "INSUFFICIENT_EVIDENCE"]
EventType = Literal[
    "status", "plan", "tool_call", "tool_result", "evidence", "nudge", "error", "final"
]

# Never allowed in any user-facing output (report, final message, evidence claims).
FORBIDDEN_WORDS = ("scam", "fraud", "fake", "stolen")


class ToolResult(BaseModel):
    """Envelope every client-side tool returns (as .model_dump())."""

    ok: bool
    data: dict = Field(default_factory=dict)
    error: str | None = None
    source_urls: list[str] = Field(default_factory=list)
    cached: bool = False


class ListingInput(BaseModel):
    """What the user pastes / uploads."""

    text: str = ""
    image_paths: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    optional_url: str | None = None
    case_id: str | None = None


class ListingFacts(BaseModel):
    """Structured output of the intake step (Grok vision + text)."""

    name: str | None = None
    address: str | None = None
    city: str | None = None
    country: str | None = None
    price_per_night: float | None = None
    currency: str | None = None
    host_name: str | None = None
    contact: str | None = None
    payment_terms: str | None = None
    claims: list[str] = Field(default_factory=list)
    # Backward-compatible: deterministic text signals observed at intake.
    observed_signals: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    """One row in the evidence ledger. Only record_evidence may create these."""

    id: str
    kind: EvidenceKind
    status: Status
    claim: str
    source_urls: list[str] = Field(default_factory=list)
    strength: Strength
    match_context: MatchContext = "NOT_APPLICABLE"
    image_id: str | None = None
    cached: bool = False
    created_at: float = Field(default_factory=time.time)


class Event(BaseModel):
    """Agent -> UI contract. One Event per thing that happens."""

    type: EventType
    step: int = 0
    text: str = ""
    payload: dict = Field(default_factory=dict)
    # payload conventions:
    #   plan        -> {}
    #   tool_call   -> {"tool": str, "args": dict}
    #   tool_result -> {"tool": str, "result": ToolResult dict}
    #   evidence    -> {"evidence": Evidence dict, "image_pair": [local_path, url] | None}
    #   final       -> {"report": Report dict}


class Report(BaseModel):
    """Final output. risk_level is set by Python scoring, never by the LLM."""

    risk_level: RiskLevel
    summary: str
    verified: list[str] = Field(default_factory=list)
    risk_indicators: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    inconclusive: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


RISK_LEVEL_TEXT: dict[str, str] = {
    "LOW_CONCERN": "Low concern – consistent with independent sources",
    "ELEVATED": "Elevated – several indicators, verify before paying",
    "HIGH_CONCERN": "High concern – multiple independent indicators",
    "INSUFFICIENT_EVIDENCE": "Not enough evidence",
}
DISCLAIMER = "Indicators, not proof. Verify with the platform or the property directly."
