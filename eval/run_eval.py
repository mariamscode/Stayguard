"""Run prepared test cases and print a small result table."""
from __future__ import annotations

import json
from pathlib import Path

from stayguard.agent import run_agent
from stayguard.cases import list_cases, load_case
from stayguard.config import TESTCASES_DIR
from stayguard.schemas import FORBIDDEN_WORDS
from stayguard.state import InvestigationState, normalize_url


def _forbidden_in(text: str) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in FORBIDDEN_WORDS)


def main() -> None:
    rows = []
    for case_id in list_cases():
        expected_path = TESTCASES_DIR / case_id / "expected.json"
        expected = json.loads(expected_path.read_text(encoding="utf-8")) if expected_path.exists() else {}
        inp = load_case(case_id)
        state = InvestigationState()
        report = None
        for event in run_agent(inp, state):
            if event.type == "final":
                report = event.payload.get("report") or {}
        level = (report or {}).get("risk_level")
        provenance_ok = all(
            normalize_url(url) in state.seen_urls
            for item in state.ledger
            for url in item.source_urls
        )
        blob = json.dumps(report or {}, ensure_ascii=False)
        rows.append(
            {
                "case": case_id,
                "level": level,
                "expected": expected.get("expected_levels"),
                "must_not_hit": level in (expected.get("must_not") or []),
                "provenance_ok": provenance_ok,
                "forbidden": _forbidden_in(blob),
                "evidence": len(state.ledger),
            }
        )
    print("| case | level | provenance | forbidden | evidence |")
    print("|---|---|---|---|---|")
    for row in rows:
        print(
            f"| {row['case']} | {row['level']} | {row['provenance_ok']} | {row['forbidden']} | {row['evidence']} |"
        )


if __name__ == "__main__":
    main()
