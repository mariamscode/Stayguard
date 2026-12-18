"""Replay every labeled case and compare it with expected.json.

Prints a table plus provenance and forbidden-word totals. Exits 1 on any failure.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from stayguard.agent import run_agent
from stayguard.cases import case_dirs, load_case
from stayguard.config import REPLAY_BANNER
from stayguard.schemas import DISCLAIMER, Report
from stayguard.scoring import score
from stayguard.security import contains_forbidden, forbidden_words
from stayguard.state import InvestigationState, normalize_url


def _matches(evidence, requirement: dict) -> bool:
    for key, expected in requirement.items():
        if getattr(evidence, key) != expected:
            return False
    return True


def evaluate_case(case_dir: Path) -> dict:
    os.environ["STAYGUARD_MODE"] = "replay"
    expected = json.loads((case_dir / "expected.json").read_text(encoding="utf-8"))
    listing = load_case(case_dir)
    state = InvestigationState()
    events = list(run_agent(listing, state))
    final = next(event for event in reversed(events) if event.type == "final")
    report = Report(**final.payload["report"])
    errors: list[str] = []

    if report.risk_level not in expected["expected_levels"]:
        errors.append(f"level {report.risk_level} not in {expected['expected_levels']}")
    if report.risk_level != score(state.ledger):
        errors.append("report risk_level does not match score()")
    for blocked in expected.get("must_not") or []:
        if report.risk_level == blocked:
            errors.append(f"level {blocked} is forbidden for this case")
    for requirement in expected.get("must_have") or []:
        if not any(_matches(row, requirement) for row in state.ledger):
            errors.append(f"missing evidence {requirement}")
    observed = state.facts.observed_signals if state.facts else []
    for signal in expected.get("must_signals") or []:
        if signal not in observed:
            errors.append(f"missing signal {signal}")

    unseen = [
        url
        for row in state.ledger
        for url in row.source_urls
        if normalize_url(url) not in state.seen_urls
    ]
    if unseen:
        errors.append(f"provenance miss: {unseen}")
    blob = " ".join(
        [
            json.dumps(report.model_dump(), ensure_ascii=False),
            " ".join(row.claim for row in state.ledger),
            " ".join(event.text for event in events),
        ]
    )
    extra_words = expected.get("forbidden_words") or list(forbidden_words())
    found = [word for word in extra_words if re.search(rf"\b{re.escape(word)}\b", blob, flags=re.IGNORECASE)]
    if found or contains_forbidden(blob):
        errors.append(f"forbidden words: {found or 'present'}")
    if DISCLAIMER not in report.summary:
        errors.append("disclaimer missing")
    replay_marked = any(
        REPLAY_BANNER in event.text
        or (
            event.type == "tool_result"
            and (event.payload.get("result") or {}).get("cached") is True
        )
        for event in events
    )
    if not replay_marked:
        errors.append("replay run was not marked cached")
    return {
        "case": case_dir.name,
        "level": report.risk_level,
        "expected": ",".join(expected["expected_levels"]),
        "evidence": len(state.ledger),
        "provenance_ok": not unseen,
        "forbidden": len(found),
        "ok": not errors,
        "errors": errors,
    }


def main() -> None:
    os.environ["STAYGUARD_MODE"] = "replay"
    rows = [evaluate_case(path) for path in case_dirs()]
    print("| Case | Level | Expected | Evidence | Provenance | Forbidden | Result |")
    print("|---|---|---|---:|---|---:|---|")
    for row in rows:
        print(
            f"| {row['case']} | {row['level']} | {row['expected']} | {row['evidence']} "
            f"| {'100%' if row['provenance_ok'] else 'FAIL'} | {row['forbidden']} "
            f"| {'pass' if row['ok'] else 'FAIL'} |"
        )
    provenance = sum(1 for row in rows if row["provenance_ok"])
    forbidden = sum(row["forbidden"] for row in rows)
    failed = [row for row in rows if not row["ok"]]
    print(f"\nProvenance: {provenance}/{len(rows)} cases at 100%. Forbidden words: {forbidden}.")
    for row in failed:
        print(f"{row['case']}: {'; '.join(row['errors'])}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
