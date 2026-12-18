"""Deterministic risk level from the ledger. The LLM never sets the level.

Allowed levels: LOW_CONCERN, ELEVATED, HIGH_CONCERN, INSUFFICIENT_EVIDENCE.
Rules follow docs/research/03_MVP_AND_ARCHITECTURE.md §13.
"""
from __future__ import annotations

from urllib.parse import urlparse

from .schemas import Evidence, RiskLevel


def _domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _independent_domains(items: list[Evidence]) -> set[str]:
    domains: set[str] = set()
    for item in items:
        for url in item.source_urls:
            domain = _domain(url)
            if domain:
                domains.add(domain)
    return domains


def _count_independent(items: list[Evidence]) -> int:
    """Same domain counts once. Items without a URL still count as one finding."""
    domains = _independent_domains(items)
    unlabeled = sum(1 for item in items if not item.source_urls)
    return len(domains) + unlabeled


def has_contradiction(ledger: list[Evidence]) -> bool:
    """True when the same check has both VERIFIED and RISK_INDICATOR rows."""
    by_kind: dict[str, set[str]] = {}
    for item in ledger:
        by_kind.setdefault(item.kind, set()).add(item.status)
    return any("VERIFIED" in statuses and "RISK_INDICATOR" in statuses for statuses in by_kind.values())


def score(ledger: list[Evidence]) -> RiskLevel:
    """Compute the risk level from evidence only."""
    verified = [item for item in ledger if item.status == "VERIFIED"]
    strong_items = [
        item for item in ledger if item.status == "RISK_INDICATOR" and item.strength == "strong"
    ]
    moderate_items = [
        item for item in ledger if item.status == "RISK_INDICATOR" and item.strength == "moderate"
    ]

    supports = len(verified)
    verified_domains = _independent_domains(verified)
    strong = _count_independent(strong_items)
    moderate = _count_independent(moderate_items)

    if strong >= 2 or (strong >= 1 and moderate >= 2):
        level: RiskLevel = "HIGH_CONCERN"
    elif strong == 1 or moderate >= 2:
        level = "ELEVATED"
    elif supports >= 2 and len(verified_domains) >= 2 and strong == 0 and moderate == 0:
        level = "LOW_CONCERN"
    else:
        level = "INSUFFICIENT_EVIDENCE"

    # Conflicting findings must not be reported as high concern.
    if has_contradiction(ledger) and level == "HIGH_CONCERN":
        return "ELEVATED"
    return level
