"""Agent loop. Owner: A.

Contract: run_agent(...) yields Event objects for the UI.
"""
from __future__ import annotations

from typing import Iterator

from .schemas import Event, ListingInput
from .state import InvestigationState


def run_agent(inp: ListingInput, state: InvestigationState) -> Iterator[Event]:
    """Run intake, tool loop, scoring and report. Signature only."""
    raise NotImplementedError("agent.run_agent")
    yield  # pragma: no cover


run_investigation = run_agent
