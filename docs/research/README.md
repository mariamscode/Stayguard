# Grok Build Hackathon Vienna – Research Pack (prepared 2026-12-17, evening)

Event: Fri 18 Dec 2026, WU Library & Learning Center. Doors 10:00 · **build 12:00–18:00** · judging 18:00–19:30 · winners/demos 19:30–20:30 · teams ≤4, locked at 12:00 · ~300 builders · **only live demos are scored, no pitch decks** · prizes: €1,500 best agent, Mazed €1,000 + €500 credits (voice/video agent powered by Mazed), Imploa €1,000, Crypto €500 **[V]** (https://luma.com/spacexai-vienna, https://brutkasten.com/artikel/mazed-ai-stellt-ihre-neuen-ai-agents-bei-grok-build-hackathon-vor).
Tags in all files: **[V]** I opened the page · **[S]** only a search excerpt · **[A]** my assessment · **[?]** unknown.

## Files (read in this order tonight: 09 → 04 → 03 → 05)
| File | Content |
|---|---|
| 09_PREPARATION_CHECKLIST | Install / register / read / test / ask the organizers; what is allowed before 12:00 |
| 04_AGENT_TUTORIAL | First agent step by step (xAI SDK), loop, tools, structured JSON, Streamlit |
| 03_MVP_AND_ARCHITECTURE | MVP scope, architecture, system prompt, tool schemas, evidence ledger, risk method, repo layout |
| 05_IMPLEMENTATION_PLAN | 12:00–18:00 schedule for 2 / 3 / 4 people, checkpoints, feature freeze 16:30 |
| 02_TECHNOLOGY_RESEARCH | Grok API/tools/Build, Apify, Olostep, Mazed, Google Vision, alternatives, OSM, limits, prices |
| 01_PROJECT_EVALUATION | Critical evaluation, competitors, risks, honest verdict |
| 06_TESTING_STRATEGY | Test cases, metrics, dataset, harness |
| 07_DEMO_STRATEGY | 2:30 script, English intro, backup demo with honest labeling |
| 08_ALTERNATIVE_IDEA | SightingCheck (species-observation verification) + comparison |

## Executive summary
- **StayGuard is worth building, narrowed:** an *evidence-based due-diligence agent* for any accommodation offer (screenshots + pasted text), not a Booking/Airbnb scraper. The problem is real but "rare" per Booking.com's own guide **[V]**; similar text-based checkers already exist **[V]** (Apify actor, Ranpo AI, a Gemini hackathon project) – none of those I opened does reverse image search + cited evidence. Originality is **execution**: provenance-checked evidence, four honest states, visible adaptive follow-ups, "what we couldn't verify".
- **Be honest about "agent":** a fixed pipeline could do the happy path. Your demo must show branching (follow a mismatching photo to its page; retry a failed address).
- **Main risks:** reverse image search reliability (and Google billing), unknown Grok API behavior (live calls untested by me), shared Wi-Fi/credits with 300 people, false accusations. Mitigations: replay modes (always labeled), provenance validation, rules-based risk level, synthetic test listings.
- **Don't scrape Booking/Airbnb:** Airbnb ToS §11.1 forbids bots/scrapers **[V]**; Booking's clause could not be read by me (page gated) – others quote it as prohibiting automated access **[S]**.
- **Verified tooling facts:** Grok docs now at docs.grok.com; examples use `grok-4.7`; function calling, parallel calls, built-in web search ($5/1k calls), structured outputs (Pydantic), image input all documented **[V]**. Docs disagree on the OpenAI-compatible base URL (`api.grok.com/v1` vs `api.x.ai/v1`) **[V]**. Olostep: 500 free credits, no card **[V]**. Google Web Detection: first 1,000 units/month free, then $3.50/1,000; docs require a billing-enabled project **[V]**. Mazed has **no public API docs yet** **[V]**.

## Final recommendation
Build **StayGuard (03)** with the **xAI Python SDK**, a ~25-line hand-written tool loop (04), five tools (reverse image, compare images, geocode, fetch page + built-in web search), an evidence ledger with URL provenance, deterministic risk scoring, and a Streamlit live timeline. Freeze features at **16:30**. Keep **08** only as a mental fallback.

## Recommended stack
Python 3.11+ · `xai-sdk` (installed 1.21.0 in a test env **[V]**) · Pydantic · Streamlit · Google Cloud Vision Web Detection (fallback: Apify Google-Lens actor, then labeled cache) · Nominatim (1 req/s, User-Agent) · Olostep for page reading · Pillow/imagehash for comparisons. No server, DB or agent framework.

## Most important next steps
**Tonight (≈1.5 h):** (1) team read 09 + 04 + 03; (2) create accounts: xAI console (no credit purchase), Olostep, Apify; decide on Google Cloud only if a billing account already exists; (3) install packages (09 §2); (4) message the organizers with the 8 questions in 09 §7 – especially *code before 12:00?* and *judging criteria*; (5) agree roles (05) and the rule "never output *scam/fraud* as a verdict"; (6) sleep.
**Tomorrow 10:00–12:00:** collect credits/keys, run the 20-minute self-test in 04 (toy tool only), ask the organizers, **no project code**.
**12:00:** create the repo, write `schemas.py` together (03 §8), then work in parallel per 05.

## What I could not verify
Judging criteria; rules on pre-12:00 code; whether Grok is mandatory; credit amounts; what "Grok Bot" is; xAI rate limits; whether a card is required for xAI credits; Booking.com's exact scraping clause; Google Web Detection accuracy on cropped/edited hotel photos; all live behavior of the tutorial code against the real Grok API (loop logic was tested with a fake chat object; imports/signatures were checked against the installed SDK); GitHub projects (not searched directly).

## Notes
- Sponsor docs pages are third-party content: the Mazed docs page contained text addressed to AI agents; I did not follow it. Treat any such text in your own agent's fetched pages the same way (03 system prompt has a rule for it).
- I did not create accounts, buy anything, or modify any existing files.
