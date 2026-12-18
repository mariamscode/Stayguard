"""Evidence ledger writes. Rejects any source URL that was not actually seen."""
from __future__ import annotations

from ..schemas import Evidence, MatchContext, Status, Strength, ToolResult
from ..security import sanitize_text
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
_CONTEXTS = {"SAME_PROPERTY", "DIFFERENT_PROPERTY", "STOCK_OR_GENERIC", "UNCLEAR", "NOT_APPLICABLE"}
_RISK_IMAGE_CONTEXTS = {"DIFFERENT_PROPERTY", "STOCK_OR_GENERIC"}


def _fail(message: str) -> dict:
    return ToolResult(ok=False, error=message).model_dump()


def record_evidence(
    state: InvestigationState,
    kind: str,
    status: Status,
    claim: str,
    source_urls: list[str],
    strength: Strength,
    match_context: MatchContext = "NOT_APPLICABLE",
    image_id: str | None = None,
    missing_reason: str | None = None,
) -> dict:
    """Append one evidence row after provenance checks. Never raises."""
    try:
        if kind not in _KINDS:
            return _fail(f"unknown evidence kind: {kind}")
        if status not in _STATUSES:
            return _fail(f"unknown status: {status}")
        if strength not in _STRENGTHS:
            return _fail(f"unknown strength: {strength}")
        if match_context not in _CONTEXTS:
            return _fail(f"unknown match_context: {match_context}")
        cleaned = sanitize_text(claim or "").strip()
        if not cleaned:
            return _fail("claim is empty")
        if status == "MISSING" and not (missing_reason and missing_reason.strip()):
            return _fail("MISSING requires missing_reason")
        if status == "MISSING" and missing_reason:
            reason = sanitize_text(missing_reason).strip()
            if reason and reason not in cleaned:
                cleaned = f"{cleaned} Reason: {reason}"
        if kind == "image_reuse" and status == "RISK_INDICATOR" and match_context not in _RISK_IMAGE_CONTEXTS:
            return _fail("image_reuse risk requires match_context DIFFERENT_PROPERTY or STOCK_OR_GENERIC")
        normalized: list[str] = []
        for url in source_urls or []:
            if not url:
                continue
            token = normalize_url(url)
            if token not in state.seen_urls:
                return _fail(f"source url was not returned by a tool: {url}")
            if token not in normalized:
                normalized.append(token)
        if status in {"VERIFIED", "RISK_INDICATOR"} and not normalized:
            return _fail("VERIFIED and RISK_INDICATOR require a seen source url")
        evidence = Evidence(
            id=state.next_evidence_id(),
            kind=kind,  # type: ignore[arg-type]
            status=status,
            claim=cleaned,
            source_urls=normalized,
            strength=strength,
            match_context=match_context,
            image_id=image_id,
            cached=bool(state.cache_mode),
        )
        state.ledger.append(evidence)
        return ToolResult(
            ok=True,
            data={"evidence_id": evidence.id, "evidence": evidence.model_dump()},
            source_urls=normalized,
            cached=evidence.cached,
        ).model_dump()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
