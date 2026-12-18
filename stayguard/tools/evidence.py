"""Evidence ledger writes.

record_evidence rejects any source_url that is not in state.seen_urls.
"""
from __future__ import annotations

from ..schemas import Evidence, MatchContext, Status, Strength, ToolResult
from ..security import contains_forbidden_words
from ..state import InvestigationState, normalize_url

_KINDS = {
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
}
_STATUSES = {"VERIFIED", "RISK_INDICATOR", "MISSING", "INCONCLUSIVE"}
_STRENGTHS = {"weak", "moderate", "strong"}
_CONTEXTS = {
    "SAME_PROPERTY",
    "DIFFERENT_PROPERTY",
    "STOCK_OR_GENERIC",
    "UNCLEAR",
    "NOT_APPLICABLE",
}
# Models often shorten the frozen kind names. Map those aliases before rejecting.
_KIND_ALIASES = {
    "address": "address_check",
    "location": "address_check",
    "name": "name_cross_check",
    "image": "image_reuse",
    "images": "image_reuse",
    "photo": "image_reuse",
    "official_site": "official_site_match",
    "price": "price_plausibility",
    "payment": "payment_request",
    "reviews": "review_pattern",
    "social": "social_mentions",
}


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
        kind = _KIND_ALIASES.get((kind or "").strip(), (kind or "").strip())
        if kind not in _KINDS:
            return ToolResult(
                ok=False,
                error=(
                    f"unknown kind: {kind}. Use one of: "
                    + ", ".join(sorted(_KINDS))
                ),
            ).model_dump()
        if status not in _STATUSES:
            return ToolResult(ok=False, error=f"unknown status: {status}").model_dump()
        if strength not in _STRENGTHS:
            return ToolResult(ok=False, error=f"unknown strength: {strength}").model_dump()
        if match_context not in _CONTEXTS:
            return ToolResult(ok=False, error=f"unknown match_context: {match_context}").model_dump()
        claim = (claim or "").strip()
        if not claim:
            return ToolResult(ok=False, error="claim is required").model_dump()
        if contains_forbidden_words(claim):
            return ToolResult(
                ok=False,
                error="claim contains a forbidden verdict word; rephrase as an indicator",
            ).model_dump()

        urls = [u.strip() for u in (source_urls or []) if u and u.strip()]
        if status in {"VERIFIED", "RISK_INDICATOR"} and not urls:
            return ToolResult(
                ok=False,
                error=f"{status} needs at least one source_url from a tool result",
            ).model_dump()

        unseen = [u for u in urls if normalize_url(u) not in state.seen_urls]
        if unseen:
            return ToolResult(
                ok=False,
                error="source_url was not returned by a tool in this run: " + ", ".join(unseen),
            ).model_dump()

        if kind == "image_reuse" and status == "RISK_INDICATOR":
            if match_context not in {"DIFFERENT_PROPERTY", "STOCK_OR_GENERIC"}:
                return ToolResult(
                    ok=False,
                    error="image_reuse RISK_INDICATOR requires match_context DIFFERENT_PROPERTY or STOCK_OR_GENERIC",
                ).model_dump()

        if image_id and image_id not in state.images and image_id not in state.image_urls:
            return ToolResult(ok=False, error=f"unknown image_id {image_id}").model_dump()

        evidence = Evidence(
            id=state.next_evidence_id(),
            kind=kind,  # type: ignore[arg-type]
            status=status,
            claim=claim,
            source_urls=urls,
            strength=strength,
            match_context=match_context,
            image_id=image_id,
            cached=state.cache_mode,
        )
        state.ledger.append(evidence)
        return ToolResult(ok=True, data={"evidence_id": evidence.id, "evidence": evidence.model_dump()}).model_dump()
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
