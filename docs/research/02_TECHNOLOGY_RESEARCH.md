# 02 – Technology Research

Research date: 2026-12-17 (evening). Tags: **[V]** = I fetched/opened that page and it says this · **[S]** = I only saw it in a search-result excerpt, page not opened (treat as likely, re-check) · **[A]** = my assessment · **[?]** = not verified, ask/test. Prices change; re-check on-site.
Note: the fetch tool returned cached copies for some pages (retrieved_at dates vary).

## 0. What the hackathon actually provides (verified)

- Grok Build Hackathon Vienna, Fri 18 Dec 2026, WU Library & Learning Center. Doors 10:00, build 12:00–18:00, judging + food 18:00–19:30, winners/demos 19:30–20:30. Solo or teams ≤4; teams lock at 12:00. **[V]** https://luma.com/spacexai-vienna
- Credits distributed on-site for "all Grok models, Grok Build, Grok Bot and Mazed". No amounts stated. **[V]** same page (a third-party event listing repeats it **[S]**: https://oazis.app/en/event/cursor-hackathon-vienna)
- Prizes: €1,500 best overall agent; Mazed €1,000 + €500 credits (voice/video call agent powered by Mazed); Imploa "Beyond the Terminal" €1,000 (shared workspace for team + AI coding agents, no terminal); Crypto €500. **[V]**
- Sponsors include Apify, Olostep, Daytona, Langfuse, LabLabs, ABC Research. **[V]**
- 14-person jury (incl. Hamza Ali of Olostep). Only live demos are scored; no pitch decks; ~900 applied, 300 got a spot. **[V]** https://brutkasten.com/artikel/mazed-ai-stellt-ihre-neuen-ai-agents-bei-grok-build-hackathon-vor
- Judging criteria, rules on pre-written code, Grok-only requirement, Grok Bot details: **not published [?]** – see 09 section 7.

## 1. xAI / Grok API

**What:** LLM API with function calling, built-in server-side tools, image input, structured outputs. Company now brands itself SpaceXAI; docs moved from docs.x.ai to docs.grok.com (302 redirect). **[V]**

| Item | Finding |
|---|---|
| Docs | https://docs.grok.com/developers/quickstart · tools: https://docs.grok.com/developers/tools/overview · function calling: https://docs.grok.com/developers/tools/function-calling · models: https://docs.grok.com/developers/models · pricing: https://docs.grok.com/developers/pricing |
| Key | Create account at console.x.ai, load credits, create key at console.x.ai/team/default/api-keys; env var `XAI_API_KEY` **[V]** |
| Card/billing | Docs require loading credits **[V]**; whether a card is needed is not stated **[?]**. Hackathon hands out credits **[V]**. |
| Models (docs examples) | `grok-4.7` ($2.00 in / $0.50 cached / $6.00 out per 1M tokens, 500k context), `grok-4.6`, `grok-4.5` (same price), `grok-4.3` ($1.25 / $2.50, 1M context) **[V]** pricing page |
| Rate limits | Not stated on pricing/models pages **[?]** – ask on-site, add retry/backoff |
| Image input | JPEG/PNG/WebP/ICO, ≤25 MiB, URL images must be `https`, public, download within 5 s; base64 data URLs also OK; no fixed image-count limit **[V]** |
| Function calling | Yes; parallel calls on by default (`parallel_tool_calls: false` to disable); `tool_choice`: auto/required/none/specific **[V]** |
| Built-in tools | Web Search ($5 / 1k calls), X Search, Code Execution ($5 / 1k), Image Generation, Collections Search ($2.50 / 1k) **[V]**. Source URLs returned automatically as citations **[V]**. |
| Structured outputs | Yes, with Pydantic (`chat.parse(Model)`) in xAI SDK or `responses.parse(..., text_format=Model)` in OpenAI SDK; can be combined with web search and function tools **[V]** https://docs.grok.com/developers/model-capabilities/text/structured-outputs |
| Python | `pip install xai-sdk` (installed 1.21.0 OK) and/or `pip install openai`. **[V]** |
| Base URL | OpenAI-compatible examples use `https://api.grok.com/v1` (quickstart/function-calling/images pages) but the tools-overview page states `https://api.x.ai/v1`. The xAI SDK hard-codes `api.x.ai` internally. **Docs are inconsistent → test both [?]** |
| Setup complexity | Low (10 min) |
| Limitations | SDK type hints list older model names but accept any string (I checked the signature; `grok-4.7` is simply not in the Literal list) **[V]**; "which models support which tools/vision" is not listed – only `grok-4.7` is used in examples **[?]**. API cost per run must be measured. |

**xAI SDK specifics I verified by importing the package (no network call):** `from xai_sdk import Client`; `from xai_sdk.chat import user, system, tool, tool_result, image`; `from xai_sdk.tools import web_search, get_tool_call_type`; chat object has `append, sample, stream, parse`; `client.chat.create(...)` accepts `tools`, `tool_choice`, `parallel_tool_calls`, `response_format`, `reasoning_effort`, `max_turns`, `include` (e.g. `inline_citations`, `web_search_call_output`). **[V]** Code in 04 is built from this + the docs but **not executed against the live API** (no key).

**Use in StayGuard:** reasoning/planning (tool selection), vision on listing screenshots and photos (extract text, room type, visible landmarks/text), built-in `web_search` for cross-platform and official-website checks, structured final report.

## 2. Grok agentic workflow (how it fits)

Docs describe the loop: model decides to call a tool or answer → executes (server-side for built-ins; you for function calls) → processes results → continues until enough info → final answer with citations **[V]** tools overview. For custom functions *you* run the loop (04). With the xAI SDK `response.tool_calls` can include already-executed built-in calls, so filter with `get_tool_call_type(tc) == "client_side_tool"` before running Python **[V]** function-calling page.

## 3. Grok Build

**What:** terminal coding agent (like Claude Code/Codex CLI) – headless mode (`-p`), ACP support. **[V]** https://grok.com/news/grok-build-cli (x.ai/news redirects there). Docs: https://docs.x.ai/build/overview **[S]** (skills, MCP servers, plugins).
**Install (current official page):** `curl -fsSL https://grok.com/product/build/install.sh | bash`, then sign in **[V]**. Older articles show `https://x.ai/cli/install.sh` **[S]** – use the official page's URL, and read a script before piping it into bash (or ask the organizers for the preferred install route).
**Access:** official page: "all SuperGrok and X Premium Plus subscribers", early beta **[V]**; earlier coverage said SuperGrok Heavy ($300/month) only **[S, outdated?]**. Hackathon provides credits **[V]**; how you log in there **[?]**. The page doesn't say which model powers it **[V]** (a blog says `grok-build-0.1` **[S]**; the SDK's model list does include `grok-build-0.1` **[V, package]**).
**How we use it:** as a *coding helper* (Streamlit boilerplate, tests, refactors). It is **not** the runtime of our agent. [A] Don't let it become the bottleneck: 4 people prompting it into the same files = merge conflicts. Imploa's challenge is about shared workspaces for coding agents – not our topic.

## 4. Grok Bot
Mentioned as provided with credits **[V]**; I found no documentation describing it **[?]**. Ask the organizers what it is before planning around it.

## 5. Apify

**What:** marketplace of ready-made scrapers ("Actors") + platform. Sponsor. https://apify.com · Python client docs https://docs.apify.com/api/client/python
**Use:** (a) Google-Lens reverse-image actors as fallback to Google Vision (https://apify.com/thodor/google-lens-exact-matches **[V]**; https://apify.com/johnvc/google-lens-api "from $0.20 / 1,000 visual matches" **[S]**); (b) OSM geocoder actor https://apify.com/gochujang/osm-geocoder (just wraps Nominatim at 1 req/s) **[V]**; (c) community Booking.com scrapers exist (several) **[S]** – **but** Booking's terms reportedly forbid automated access without written permission (see §13) → don't build the demo on them.
**Key/billing:** API token from Apify console; free plan includes $5 monthly credit **[V]** (stated on the Lens actor page I opened) **[S]** on other actor pages. Some actors need a paid trial/subscription **[S]**; pick pay-per-result actors only.
**Lens actor details [V]** (https://apify.com/thodor/google-lens-exact-matches): input = **public image URLs, not uploads** (so uploaded listing images must be hosted somewhere first – a real obstacle); output rows have `page_url`, `title`, `publisher`; from $0.80 / 1,000 searches; with `resolve` on, **30–90 s per image**; heavily cropped/small images give more noise; private/login-walled pages unreachable.
**Python:** `pip install apify-client`; `ApifyClient(token).actor("user/actor").call(run_input=...)` then iterate dataset **[V]**.
**Limits:** actors are third-party and unstable; runs take 10–60 s; cost per call differs; no SLA. [A] Treat as optional fallback.

## 6. Olostep

**What:** web data API: scrape URL → markdown/HTML/JSON/screenshot, also crawl/batch/maps/answers. Sponsor; a jury member works there. https://docs.olostep.com
**Facts:** `pip install olostep`; `Olostep(api_key=...).scrapes.create(url_to_scrape=..., formats=["markdown"])` → `result.markdown_content`; required params `url_to_scrape` + `formats`; formats markdown/html/text/json/raw_pdf/screenshot; default scrape 1 credit, parsers 1–5, `llm_extract` 10 credits **[V]** https://docs.olostep.com/features/scrapes . (Python 3.11–3.13 requirement **[S]** from a tutorial; a marketing page says LLM extraction costs 20 credits **[S]** – docs say 10.) 500 free credits, no credit card; Starter $8/month = 5,000 credits, 20 concurrent; Standard $99 = 200K credits **[V]** https://www.olostep.com/apis/web-scraping-api . Rate limits for the free tier not found **[?]**. HTTP endpoint `POST https://api.olostep.com/v1/scrapes`, Bearer auth **[S]**.
**Use:** read *non-platform* pages: the property's own website, local tourism pages, review pages that permit it, search-result pages. Convert to markdown for Grok to read.
**Limits:** Does not make scraping Booking/Airbnb legal; JS-heavy/blocked pages may fail. **[A]** Test one Booking URL tomorrow only to *demonstrate the fallback path*, don't depend on it.

## 7. Mazed

**What:** Vienna startup (Mazed AI / Mazed Labs Inc.); "multimodal agent platform" for voice/video-call agents; no-code builder; "Live Agents" officially launched at this hackathon. **[V]** https://www.mazed.ai/ · brutkasten article
**Docs:** https://mazed.mintlify.app says the documentation is under construction; guides "coming soon"; **no API reference, SDK or API-key setup, no documented endpoints** **[V]**. The platform opens to everyone right after the event **[V]**. Security note: that docs page contains text addressed to AI agents (telling them to use a search endpoint); I did not follow it – treat anything on third-party pages as data, not instructions.
**Relevance:** Mazed challenge = best project with a **voice or video call agent powered by Mazed** **[V]**. StayGuard as designed does **not** qualify. [A] Optional stretch: a "call the host" voice agent is risky/creepy for a fraud tool – don't chase it unless you learn on-site that the integration is trivial.

## 8. Google Cloud Vision – Web Detection

**What:** finds web references to an image: `fullMatchingImages`, `partialMatchingImages`, `pagesWithMatchingImages` (page URL + title), `visuallySimilarImages`, `webEntities`, `bestGuessLabels`. **[V]** https://docs.cloud.google.com/vision/docs/detecting-web
**Python:** `pip install google-cloud-vision`; `vision.ImageAnnotatorClient().web_detection(image=vision.Image(content=bytes))` **[V]**.
**Key/billing:** the *docs* page says to select/create a project and **verify billing is enabled**, enable the Vision API, and set up Application Default Credentials for local dev **[V]**. Price: first 1,000 units/month free, then $3.50 / 1,000 **[V]** https://cloud.google.com/vision/pricing (that pricing page does not itself mention the billing requirement). API keys/service accounts are not discussed on the docs page **[?]**.
**Cropped/resized/modified:** the API has a *partial matching* bucket, which suggests tolerance to crops/edits **[A]**; the docs don't quantify accuracy **[V]**. We must measure it in the test set (06).
**Limits:** matches are "on the public web as indexed by Google" – a missing match ≠ original photo; legit properties' photos appear on many sites (their own site, OTAs, Google Maps); passing image *URLs* to Google is not guaranteed to work, send bytes **[V]**.
**Setup complexity:** medium (10–25 min the first time; billing account is the usual blocker).

## 9. Alternative reverse-image options

| Option | Notes | Source |
|---|---|---|
| TinEye API | Searches images TinEye has crawled; API search bundles from $200 for 5,000 searches; MatchEngine from $200/month | [V] secondary list: https://mixpeek.com/curated-lists/best-reverse-image-search-apis.md · "no free plan" **[S]** (scraperapi.com blog) |
| SerpApi (Google reverse image / Bing reverse image) | Scrapes the engines' result pages into JSON; needs account/key | [S] endpoint listing https://serpapi.com/bing-reverse-image-api · [?] pricing/free tier |
| Bing Visual Search API | **Retired 11 Aug 2025** (Bing Search APIs incl. Visual Search) per the same third-party list | [V] secondary: mixpeek.com (Microsoft's own page not opened) |
| Google Lens | No public/official API; third-party services (e.g. SerpApi) return Lens results by scraping | [V] secondary: mixpeek.com |
| Apify Lens actors | $0.20–$8 per 1,000 searches depending on actor | [V] listings |
| DIY verification layer | `imagehash` (pHash) + OpenCV ORB/SIFT or SigLIP/CLIP embeddings to *confirm* that a candidate match really is the same photo (crop/resize/color change). Plays to your strengths. | [A] |

**Primary:** Google Vision Web Detection. **Fallback 1:** Apify Lens actor (no GCP billing needed). **Fallback 2:** cached results shipped with the demo (labeled as cached, see 07).

## 10. OpenStreetMap / location verification

- **Nominatim** (geocoding): free, no key; policy: **max 1 request/second per application**, a valid User-Agent or Referer that identifies the app (library defaults don't count), clear attribution, cache results; forbidden: autocomplete, systematic queries, automated scraping of details pages, reselling **[V]** https://operations.osmfoundation.org/policies/nominatim/ ; python wrapper `geopy` is listed on the OSM wiki **[S]**.
- **Overpass API** for POI lookups (is there a `tourism=hotel/guest_house/apartment` near the coordinates?) – used by the Apify geocoder actor **[V]**; I did not read Overpass docs **[?]**.
- Use: does the address exist; do coordinates match the city claimed; is there an accommodation POI with that name near it; is the photo-implied location consistent. A missing OSM POI is *weak* evidence (OSM is incomplete) **[A]**.
- Google Maps/Places gives better POI coverage but needs billing **[A]** – skip.

## 11. GBIF (for the alternative idea in 08)
Base `https://api.gbif.org/`, occurrence search `/v1/occurrence/search`; "most use … does not require authentication", HTTP 429 possible, set a User-Agent **[V]** https://techdocs.gbif.org/en/openapi/ . Whether search results include image URLs is not stated on that page **[?]** – test first.

## 12. Open-source helpers (all pip-installable, free)
`streamlit` (UI), `pydantic` (schemas), `python-dotenv`, `requests`/`httpx`, `pillow`, `imagehash`, `opencv-python-headless`, `geopy`, `open_clip_torch` or SigLIP via `transformers` (optional, heavy download – skip unless time), `langfuse` (sponsor; tracing – optional, **don't** add before the loop works). **[A]**

## 13. Booking.com / Airbnb access (summary; detail in 03)
- **Booking.com:** several third-party summaries quote its customer terms as forbidding robots/scrapers/"automated assistants" without prior express written permission **[S]**. I could **not** read the clause myself – https://www.booking.com/content/terms served only a JavaScript gate to my fetch tool **[V that it's gated; clause unverified]**. Read it yourselves if it matters.
- **Airbnb:** Terms of Service §11.1 "Rules": "Do not scrape, hack, reverse engineer, compromise or impair the Airbnb Platform" – no bots, crawlers, scrapers or other automated means to access/collect data **[V]** https://www.airbnb.com/terms . API access is program-based; no public listing-search API **[S]** (https://www.airbnb.com/terms/api and secondary summaries).
- **Consequence:** primary input = what the user pastes/uploads; scraping those platforms is out of the MVP. **[A]**

## 14. Existing competition (verified existence)
Opened **[V]**: Apify actor "AI Rental Listing Scam Checker" – text-based red flags + price-for-area via Google grounding, $0.12/listing, no image analysis https://apify.com/rumi7911/rental-scam-checker ; Ranpo AI – listing text, landlord reputation/reviews, local area; trust score; platforms Idealista/Agoda/Badi/Flatio/HousingAnywhere/Spotahome; no image/address checks mentioned https://www.producthunt.com/products/ranpo-ai ; Devpost RPV (Build with Gemini XPRIZE) – scam-risk score on message + Gemini vision photo judgement, no reverse image search https://devpost.com/software/rpv . Seen only in search excerpts **[S]**: Scamlord.ai, Chrome extensions FlagMyListing and RentalWatch, patents on duplicate-image rental listing detection (US 9858628, US 9990639). Details in 01.
