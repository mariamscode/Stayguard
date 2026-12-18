# stayguard/schemas.py
# Contract between agent, tools, scoring and UI. Freeze after initial review.
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

Status = Literal["VERIFIED", "RISK_INDICATOR", "MISSING", "INCONCLUSIVE"]
RiskLevel = Literal["LOW_CONCERN", "ELEVATED", "HIGH_CONCERN", "INSUFFICIENT_EVIDENCE"]
MatchContext = Literal["SAME_PROPERTY", "DIFFERENT_PROPERTY", "STOCK_OR_GENERIC", "UNCLEAR", "NOT_APPLICABLE"]
Strength = Literal["weak", "moderate", "strong"]

class ListingFacts(BaseModel):
    """Structured extraction from listing text + screenshots (Grok Vision / parse)."""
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

class ToolResult(BaseModel):
    """Standard return type for every tool. Provenance lives in source_urls."""
    ok: bool
    data: dict = Field(default_factory=dict)
    error: str | None = None
    source_urls: list[str] = Field(default_factory=list)
    cached: bool = False

class Evidence(BaseModel):
    """One row in the evidence ledger. Only record_evidence may create these."""
    id: str
    kind: str
    status: Status
    claim: str
    source_urls: list[str]
    strength: Strength
    match_context: MatchContext = "NOT_APPLICABLE"
    image_id: str | None = None
    cached: bool = False
    created_at: float

class Event(BaseModel):
    """Streamed to the UI. type is the render contract."""
    type: Literal["status", "plan", "tool_call", "tool_result", "evidence", "nudge", "error", "final"]
    step: int
    text: str = ""
    payload: dict = Field(default_factory=dict)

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

class ListingInput(BaseModel):
    """What the user pastes / uploads."""
    text: str = ""
    image_paths: list[str] = Field(default_factory=list)
    optional_url: str | None = None
