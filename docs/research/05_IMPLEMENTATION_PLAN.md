# 05 – Six-Hour Implementation Plan (12:00–18:00, Fri 18 Dec)

Facts: build 12:00–18:00, then judging + food 18:00–19:30, winners/demos 19:30–20:30 **[V]** https://luma.com/spacexai-vienna. Only live demos are scored **[V]** (brutkasten). **Assume the demo-ready build must exist at 18:00 sharp.** Time boxes below are my estimates **[A]**; they assume the architecture in 03 and no major API surprises.

## 0. Principles
1. **Vertical slice first:** by 14:00 one image → one real reverse search → one evidence card in the UI. Then widen.
2. **Interfaces before code:** `schemas.py` (Event, Evidence, ToolResult, ListingFacts, Report) is written together in the first 20 minutes and then frozen. Changes need a team-wide "ping".
3. **Everyone can work offline from everyone else** using stubs: UI uses a mock event stream; agent uses stub tools; tools have a CLI test script.
4. **Cache mode from the start:** every tool writes its real result to `cache/…`; the demo can then replay (labeled).
5. **Feature freeze 16:30.** After that: bugs, tuning, rehearsal only.
6. Short commits to `main` (no long branches), pull before each push; one person owns each file (below).

## 1. Interfaces everyone agrees on (written at 12:05–12:20)

```python
# stayguard/schemas.py   (see 03 §8)  ToolResult, Evidence, Event, ListingFacts, Report
# Tool contract:   def tool_fn(**kwargs) -> dict   # returns ToolResult.model_dump()
# Agent contract:  def run_investigation(inp: ListingInput, state: InvestigationState) -> Iterator[Event]
# UI contract:     renders Event.type in {status, plan, tool_call, tool_result, evidence, nudge, error, final}
# Mock for UI:     data/mock_events.json  – 15 hand-written events (includes cached=true, one RISK_INDICATOR with an image pair)
```

## 2. Dependencies

```
schemas.py ─► (tools | agent | UI) in parallel
tools (reverse_image, geocode, fetch_page) ─► agent integration (needs ≥2 real tools)
evidence.py (record_evidence + provenance) ─► scoring.py ─► report.py
agent ─► UI live mode        UI mock mode needs only schemas
test cases (data/) ─► eval/run_eval.py ─► prompt/scoring tuning
cache recorded from live runs ─► replay mode ─► backup demo
```

## 3. Schedule – 4 people (A agent, B image tools, C geo/web/evidence/scoring, D UI/data/demo)

| Time | A – Agent core | B – Image tools | C – Geo/Web/Evidence/Scoring | D – UI, data, demo | Deliverable / checkpoint |
|---|---|---|---|---|---|
| 12:00–12:20 | Repo, venv, `.env`, **all** pair on `schemas.py` | same | same | same | `schemas.py` merged, everyone can `import stayguard` |
| 12:20–13:00 | `llm.py` + intake (`chat.parse(ListingFacts)` on text+image); first loop with 1 stub tool | Google Vision / Apify call for one image; save raw JSON to `cache/` | `geocode.py` (Nominatim, 1 req/s, User-Agent) + `fetch_page.py` (Olostep) with CLI test | Streamlit skeleton with mock events; make 3 test inputs (see 06) | Each tool runs from CLI; UI renders mock |
| 13:00–14:00 | Real loop with tools, system prompt v1, `record_evidence` hookup | `reverse_image` returns the ToolResult contract (matches, source_urls); `compare_images` v1 (side-by-side PNG, pHash) | `record_evidence` validation + `scoring.py` + unit tests with hand-made ledgers | Evidence cards, risk badge, side-by-side component | **14:00 CHECKPOINT 1:** CLI run: one listing → ≥2 real tool calls → ledger → risk level printed |
| 14:00–14:30 | Run on test case 1 & 2, read the whole transcript, fix prompt | Fallback path (Apify Lens or cache) behind same function | Coverage gate (missing-check nudge) + stop conditions | UI live mode wired to `run_investigation` | Streamlit shows live events from the real agent |
| 14:30–14:50 | **Rotating lunch break** – never everyone at once | | | | |
| 14:50–15:30 | `report.py` (tool-less `chat.parse(Report)`; drop statements with unknown evidence ids) | `compare_images` ORB/pHash confirm; handle download failures | Cache/replay mode (`STAYGUARD_MODE`) | Final report view, source links, disclaimer, "cached" badges | **15:30 CHECKPOINT 2:** full run end-to-end in live **and** replay mode |
| 15:30–16:30 | Test cases 3–5, tune prompt/thresholds with C | Image accuracy checks on the test set | `eval/run_eval.py` prints metrics (06) | Demo case selector, polish timeline, record cache for all demo cases | Metrics table (even if rough); cache recorded |
| **16:30** | **FEATURE FREEZE** – tag `v1-freeze` | | | | Only bug fixes after this |
| 16:30–17:15 | Fix top-3 bugs from transcripts | Fix image edge cases | Fix scoring edge cases | **Rehearsal #1** (timed 2:30), record backup video | Backup video exists |
| 17:15–17:45 | README, `.env.example`, push, final dependency check | Verify keys/quotas for demo | Run the full demo set once more in live mode | **Rehearsal #2**, laptop setup, hotspot test, projector adapter | Demo laptop ready, cache committed |
| 17:45–18:00 | **Contingency / no new changes.** Last live run; close other apps; disable notifications | | | | Ready at 18:00 |

Time budget reality check [A]: the two risk items are Google billing/credentials (B, first 40 min) and prompt tuning (A, 14:00–16:30). If B has no working reverse image by **13:30**, switch to Apify Lens; if that fails by **14:15**, use cached results for the *image* tool and keep the rest live (labeled).

## 4. Schedule – 3 people (A agent+scoring, B tools, C UI/data/demo)

| Block | A | B | C |
|---|---|---|---|
| 12:00–12:20 | schemas (all) | schemas (all) | schemas (all) |
| 12:20–14:00 | intake, loop, prompt, `record_evidence`, scoring | reverse_image (Vision→Apify fallback, cache), geocode, fetch_page; CLI tests | UI with mock events, test inputs |
| 14:00 | **Checkpoint 1** (CLI end-to-end) | | |
| 14:00–15:30 | coverage gate, stop conditions, report.py | compare_images (side-by-side), cache/replay | live wiring, evidence cards, image pairs, final report view |
| 15:30 | **Checkpoint 2** (live + replay) | | |
| 15:30–16:30 | tuning with test cases, eval script | image/geo checks, record cache | demo selector, polish, record cache |
| 16:30 | **Freeze** | | |
| 16:30–18:00 | bugs, README | bugs, key/quota check | rehearsals ×2, backup video, laptop setup |
Lunch rotates; nobody leaves for >15 min.

## 5. Schedule – 2 people (P1 agent+scoring+geo/web, P2 images+UI+demo)

Cut: `compare_images` ORB (keep pHash + side-by-side display only), `fetch_page` (use `web_search` only), price/review checks, replay-mode polish (just store one JSON per demo case).

| Block | P1 | P2 |
|---|---|---|
| 12:00–12:20 | schemas (both) | schemas (both) |
| 12:20–14:00 | intake + loop + prompt + `record_evidence` + `geocode` | `reverse_image` (+ fallback + cache), Streamlit skeleton with mock events |
| 14:00 | **Checkpoint 1** (CLI end-to-end with image + geo tools) | |
| 14:00–15:30 | scoring, coverage gate, stop conditions, report | side-by-side + evidence cards, live wiring, test inputs |
| 15:30 | **Checkpoint 2** (live run in UI) | |
| 15:30–16:30 | tuning on 3 test cases (1 legit, 1 fabricated, 1 reused-images) | cache for demo cases, polish, final report view |
| **16:30** | **Freeze** | |
| 16:30–18:00 | bugs, README | rehearsals ×2, backup video, laptop |
Realistic scope for 2: 3 tools + `web_search`, 3 demo cases. [A]

## 6. Testing checkpoints
- 13:00: each tool callable from CLI with a canned input; unit test for `scoring.py` (5 ledgers → expected levels).
- 14:00: transcript review of 1 run – is every evidence URL in `seen_urls`? Are there any "scam/fraud" words?
- 15:30: run all 5 cases; tick the table in 06 (even manually).
- 16:30: run the 3 demo cases in **live** and in **replay**; time them; note API cost.
- 17:30: cold start on the demo laptop (fresh terminal, keys loaded, hotspot on).

## 7. Demo preparation (D / C owner) – see 07
- 16:30 pick final 3 demo cases (legit-looking → fabricated → mixed). Record cache + screen video.
- Print/PDF nothing; judges see **live demo only [V]**.
- Rehearse: 30 s intro, 2 min demo, 30 s "what we'd do next"; one person drives, one talks.

## 8. Decision rules (avoid arguments under stress)
- Anything not working for 20 min → ask the owner to timebox; at 40 min → cut or swap to fallback.
- No new tools after 15:30. No refactors after 14:00.
- If the agent's behavior is too random: lower `temperature` (if exposed), shorten tool list, and tighten the prompt instead of adding code.
- If time is short, cut in this order: price check → review check → ORB compare → fetch_page → Langfuse → UI polish. **Never cut:** provenance check, "MISSING" handling, disclaimer, replay mode.

## 9. Parallel work map (who can start without waiting)
At 12:20 every role has an unblocked task: A (intake + loop with stub), B (vision call), C (geocode/fetch + scoring tests), D (UI with mock). Blocking moments: 14:00 (A needs B & C's tool functions), 15:30 (D needs live events). Use stub results shaped exactly like `ToolResult` until the real ones land.
