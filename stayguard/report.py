"""Build the final Report from the ledger. Owner: A."""
from __future__ import annotations

from .schemas import Report, RiskLevel
from .state import InvestigationState


def build_report(state: InvestigationState, risk_level: RiskLevel) -> Report:
    """Create a report that cites ledger evidence ids only. Python sets risk_level."""
    raise NotImplementedError("report.build_report")
