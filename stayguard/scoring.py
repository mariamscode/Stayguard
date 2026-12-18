"""Deterministic risk level from the ledger. The LLM never sets this."""
from __future__ import annotations

from urllib.parse import urlparse

from .schemas import Evidence, RiskLevel


def source_domain(url: str) -> str | None:
    """Independent source identity. www. is ignored. Non-http URLs do not count."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host or None


def score(ledger: list[Evidence]) -> RiskLevel:
    """Apply the frozen rule table.

    A ledger that contains at least one VERIFIED row and one RISK_INDICATOR is
    contradictory and is capped at ELEVATED.
    """
    risks = [row for row in ledger if row.status == "RISK_INDICATOR"]
    verified = [row for row in ledger if row.status == "VERIFIED"]
    strong = sum(1 for row in risks if row.strength == "strong")
    moderate = sum(1 for row in risks if row.strength == "moderate")
    domains: set[str] = set()
    for row in verified:
        for url in row.source_urls:
            domain = source_domain(url)
            if domain:
                domains.add(domain)

    if strong >= 2:
        level: RiskLevel = "HIGH_CONCERN"
    elif strong >= 1 or moderate >= 2:
        level = "ELEVATED"
    elif not risks and len(domains) >= 2:
        level = "LOW_CONCERN"
    else:
        level = "INSUFFICIENT_EVIDENCE"

    if risks and verified and level == "HIGH_CONCERN":
        return "ELEVATED"
    return level
