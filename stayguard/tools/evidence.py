"""Evidence ledger writes. Owner: A.

record_evidence rejects any source_url that is not in state.seen_urls.
"""
from __future__ import annotations

from ..schemas import MatchContext, Status, Strength, ToolResult
from ..state import InvestigationState


def record_evidence(
    state: InvestigationState,
    kind: str,
    status: Status,
    claim: str,
    source_urls: list[str],
    strength: Strength,
    match_context: MatchContext = "NOT_APPLICABLE",
    image_id: str | None = None,
) -> dict:
    """Append one evidence row after provenance checks. Returns ToolResult and never raises."""
    try:
        raise NotImplementedError("tools.record_evidence")
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
