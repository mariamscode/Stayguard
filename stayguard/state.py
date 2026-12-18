# stayguard/state.py
from dataclasses import dataclass, field
from typing import Any
from .schemas import ListingFacts, Evidence

@dataclass
class InvestigationState:
    facts: ListingFacts | None = None
    images: dict[str, str] = field(default_factory=dict)  # image_id -> path
    ledger: list[Evidence] = field(default_factory=list)
    seen_urls: set[str] = field(default_factory=set)
    tool_log: list[dict] = field(default_factory=list)
    step: int = 0
    cache_mode: bool = False
    extra: dict[str, Any] = field(default_factory=dict)
