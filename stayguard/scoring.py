"""Deterministic risk level from the ledger. Owner: A. The LLM never sets the level.

Allowed levels: LOW_CONCERN, ELEVATED, HIGH_CONCERN, INSUFFICIENT_EVIDENCE.
"""
from __future__ import annotations

from .schemas import Evidence, RiskLevel


def score(ledger: list[Evidence]) -> RiskLevel:
    """Compute the risk level from evidence only."""
    raise NotImplementedError("scoring.score")
