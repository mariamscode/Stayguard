# 07 – Live Demo Strategy

Facts: judging + food 18:00–19:30, winners announced and demos 19:30–20:30 **[V]** https://luma.com/spacexai-vienna ; only live demos are scored, no pitch decks **[V]** (brutkasten). Whether judging is booth-style or on stage, and the slot length, are **unknown [?]** → prepare a **90-second booth version** and a **2:30 stage version** from the same flow.

## 1. Demo principles
1. **Show the investigation, not the result.** The timeline and evidence cards appearing one by one *are* the demo.
2. **One live hero case (fabricated, synthetic) + one quick contrast case (legit).** Never use a real business as the "bad" example.
3. **Say what's cached.** Anything replayed carries a visible badge and you say it out loud (see §6).
4. **No slides.** Put "How it's built" and "Our test results" as tabs inside the app (≤10 s each).

## 2. Storyboard (2:30)

| Time | On screen | You say (see script) | What must be visible |
|---|---|---|---|
| 0:00–0:20 | Empty app, big title "StayGuard" | Hook + problem | – |
| 0:20–0:40 | Paste listing text + upload 3 photos; label `SYNTHETIC TEST LISTING` | What the user does | Input panel |
| 0:40–1:10 | Press *Investigate*. Timeline: "Plan: check photos, address, name" → `reverse_image_search` runs | "It decides what to check" | Live tool call + args |
| 1:10–1:35 | Match appears on a **different property's page** → agent runs `fetch_page` → `compare_images` → **side-by-side** card | Highlight the second hop | Image pair + source link |
| 1:35–1:55 | `geocode_address` → *not found*; agent **retries** with name + city; web_search finds nothing | "Not found is weak evidence – it keeps looking, then records it as missing" | A retry + MISSING card |
| 1:55–2:20 | Final report: level badge (e.g. *Elevated*), sections *Verified / Risk indicators / Missing / Inconclusive*, clickable sources, disclaimer | Explain the report and what it did *not* conclude | Provenance + limits |
| 2:20–2:30 | Switch to preloaded legit case → *Low concern*, 2 verified sources, SAME_PROPERTY image matches | Contrast + test table tab | Zero false alarm |

## 3. English introduction (≈25 s, read it aloud twice)
> "Hi, we're **[team]**. Fake or copied accommodation photos are one of the classic ways travelers get scammed — Booking.com's own guide lists stolen property images and off-platform payment requests. Checking by hand means ten tabs and a lot of guessing. **StayGuard is an investigation agent**: you give it a listing, and it decides which checks to run, collects evidence from independent sources, and tells you what is verified, what looks suspicious, and — just as important — what it could *not* verify. It never accuses; it shows sources."

## 4. Demo script (≈2:00, two speakers: **Driver** at keyboard, **Voice**)
1. **Voice:** "Here's a listing we made up for this demo — it's clearly labeled synthetic. A 'Seeblick apartment in central Vienna' at a price that is too good. The traveler pastes the text and uploads the photos."  **Driver:** paste, upload, click *Investigate*.
2. **Voice:** "Notice we don't tell the agent what to do. It reads the listing and plans: photos first, then the address, then whether the place exists anywhere else."  *(Plan event appears.)*
3. **Voice:** "First tool: reverse image search on the photos."  *(tool_call → tool_result.)* "A photo matches a page about a *different* place. A real property would match its own website. So the agent follows up…"  *(fetch_page → compare_images → side-by-side.)* "…it opens that page and compares the pictures. Same image, different property, here's the source link."
4. **Voice:** "Now the address."  *(geocode → not found → retry.)* "Not found. The agent doesn't conclude anything yet — absence is weak evidence. It tries the name plus city, searches the web for an official site, and finds nothing. It records that as *missing*, not as proof."
5. **Voice:** "Finally the report. The risk level is computed by plain rules from the evidence, not by the language model. Every statement here links to something the agent actually retrieved. And at the bottom: what we couldn't verify."
6. **Voice (10 s):** "Now a legitimate property: same agent, different evidence — photos match the hotel's own website, the address resolves, official site matches. Result: low concern. We evaluated seven hand-built cases; the table is in this tab."
7. **Close (5 s):** "StayGuard: evidence, not accusations."

Prepare **two backup sentences**: (a) for a tool failure: "That tool timed out — watch: the agent records it as missing and carries on." (b) for a slow step: "While it works: every tool call here is chosen by the model; our code only executes and validates."

## 5. Making the live run robust
- **Choose the hero case so the reverse hit is certain**: use a Commons photo whose public page is known to rank in Google (test it tomorrow ≥3×; keep 2 alternative images).
- Pre-run the hero case 3× in live mode; keep the best transcript as a **cache** (§6). Don't rely on a lucky run.
- Keep `max_steps` low (8–10) and `reasoning_effort` low if available **[V param exists; effect untested]** for speed. Target ≤ 75 s end-to-end [A].
- Use the UI at 125% zoom, dark text on light; tool names large; images full width.
- Don't click external links live except one prepared safe page (Commons).

## 6. Backup demonstration (honest labeling is non-negotiable)

Modes (sidebar switch `Live / Replay tools / Replay run`):
1. **Live** – everything real.
2. **Replay tools** – Grok runs live, but external tools (Vision, Olostep, Nominatim, Lens) return **recorded outputs**. Banner: **"TOOL OUTPUTS REPLAYED – recorded 2026-12-18 16:41"**; every tool_result card shows `⏺ replayed`.
3. **Replay run** – no API at all: the saved event stream is played back at original speed. Banner: **"RECORDED RUN – not live"** in red; report header repeats it.
4. **Video** – screen recording of a live run (also labeled in its file name and first frame).
Say it aloud: *"Wi-Fi is unreliable, so I'm switching to a recording of the same run from 16:41."* Judges accept honesty; they punish disguised replays. (If the organizers say recordings are not allowed, ask 09 §7 question 5 – then rely on modes 1–2.)

Switch rules: tool call hasn't returned in **10 s** → say the line and switch to mode 2; LLM call fails twice → mode 3. The person at the keyboard owns the decision; the other person keeps talking.

Prep checklist (17:15–17:45): cache committed and tested **with Wi-Fi off**; phone hotspot tested; API credits left checked; keys in `.env`; laptop on power; notifications off; display mirroring tested with the adapter; the same repo on the second laptop; video file on desktop; browser tabs: app + one safe source page.

## 7. Visual design checklist
- Status colors: VERIFIED (green), RISK_INDICATOR (red-orange), MISSING (grey), INCONCLUSIVE (amber) + icon + text (don't rely on color only).
- Level badge uses neutral words (*Low concern / Elevated / High concern / Not enough evidence*).
- Evidence card: claim, status, strength, domain + title + link, `⏺ replayed` badge if applicable.
- Persistent footer: "Indicators, not proof. Verify with the platform or the property."
- Tabs: *Investigation*, *Evaluation (7 cases)*, *How it works* (diagram from 03).

## 8. Likely questions (prepare one-line answers)
| Question | Answer |
|---|---|
| "Why an agent and not a script?" | "A script runs the same checks; here the next check depends on what was found – like following a mismatching photo to its page or retrying an address." |
| "How do you avoid false accusations?" | "Four evidence states, a rules-based risk level, reuse only counts when the matching page is a *different* property, and 'not found' never counts as proof." |
| "Doesn't it hallucinate sources?" | "The code rejects any URL the tools didn't return; the report only cites evidence IDs in the ledger." |
| "Does it work on Booking/Airbnb?" | "From screenshots and pasted text – we don't scrape them; their terms restrict automated access." (Airbnb §11.1 **[V]**; Booking **[S]**) |
| "What does it cost per check?" | "[measured number from the eval] – mostly tokens plus one Vision call." |
| "How do you know it works?" | "Seven hand-built cases, three runs each; zero false alarms on the legit case; here's the table." |
| "What would you do next?" | "Browser extension, more sources (maps, registries), multilingual listings, user feedback loop." |
