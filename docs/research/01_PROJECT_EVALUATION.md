# 01 – Critical Evaluation of StayGuard AI

Tags: **[V]** I opened the page · **[S]** only a search excerpt · **[A]** my assessment · **[?]** unknown. I tried to be critical; where I'm guessing, it says so.

## Bottom line (read this first)
- **Go, but with a narrowed pitch.** The problem is real, the demo can be visual, and the idea fits the event theme (agents that run a process end to end **[V]** https://luma.com/spacexai-vienna). 
- **It is not original as an idea** (several "rental/listing scam checkers" exist). Your edge must be **execution: evidence you can click, honest "not verified" states, and a live investigation that visibly adapts.** **[A]**
- **Biggest danger:** the demo hinges on one fragile step (reverse image search returning a convincing, correct match live). Build the cache/replay mode early and choose test images whose public source you know. **[A]**
- The "agent" claim is only credible if the demo shows **at least one branching decision** a fixed script wouldn't make (see §5).

## 1. Is this a real and relevant problem?
**Yes, but "rare-but-nasty", not "epidemic".**
- Booking.com's own scam guide says vacation-rental scams are "rare" but happen, and lists *fake listings*, *stolen property images* (photos taken from legitimate listings with contact/payment details changed), *urgent pressure*, *suspicious payment methods* (wire transfers, prepaid cards, crypto), and *contact manipulation*; it advises reverse image search and paying only through the platform **[V]** https://www.booking.com/articles/how-to-avoid-holiday-home-scams.html . → The platform itself names exactly the checks StayGuard automates.
- Airbnb has "scrapped 59,000 fake listings and prevented another 157,000" (no timeframe given) and screens new listings against ~1 million existing ones with 100+ risk factors incl. duplicate photos **[V]** https://www.islands.com/1515551/tips-spotting-fake-photos-airbnb-listing/ (a travel-media article, not Airbnb's primary statement).
- A survey figure (1 in 10 Australian travellers saw manipulated/misleading listings, McAfee) appears in a news piece **[S]** https://www.canberratimes.com.au/story/9307149/ – not opened, don't quote it on stage.
- **Critical point [A]:** big platforms already screen their own listings and protect payments *on-platform*. The residual risk is largely **off-platform**: direct-booking offers, ads on classifieds/social media, "pay me directly" messages, cloned sites. → Position StayGuard as a **pre-booking due-diligence check for any listing a traveler is unsure about** (screenshots from anywhere), not as "Booking.com fraud detector".

## 2. Existing products, startups, projects, papers (only what I could check)

| What | What it does (per its own page) | Reverse image search? | Source |
|---|---|---|---|
| Apify actor "AI Rental Listing Scam Checker" | Text red-flag patterns + price-for-area check with live Google grounding; $0.12 per listing | No – text only | **[V]** https://apify.com/rumi7911/rental-scam-checker |
| Ranpo AI (Product Hunt, launched 2026) | Listing-text scan, landlord reputation/review analysis, local-area context, trust score; supports Idealista, Agoda, Badi, Flatio, HousingAnywhere, Spotahome | Not mentioned | **[V]** https://www.producthunt.com/products/ranpo-ai |
| "RPV – RemotePropView" (Devpost, Build with Gemini XPRIZE) | Scam-risk score on listing text, Gemini vision judges whether a photo is a real unit vs stock/AI image, Maps/Street View data, paid tiers | No – vision model only | **[V]** https://devpost.com/software/rpv |
| Scamlord.ai; Chrome extensions FlagMyListing, RentalWatch | Contact-info validation / pattern checks / crowd reports | Unknown | **[S]** (search excerpts only) |
| Platform-internal detection (Airbnb) | Duplicate-photo and behavior screening | Internal | **[V]** islands.com article above |
| Image-forensics vendors (e.g. Vaarhaft blog on rental fraud) | B2B pipelines: near-duplicate reverse image search, synthetic-media detection | Yes (B2B) | **[S]** https://www.vaarhaft.com/blog/detect-fake-rental-listings |
| Patents on duplicate-image/duplicate-listing detection | Thumbprint comparison of listing images; ML on listing features | Internal | **[S]** US 9858628, US 9990639 (search excerpts) |
| Research | Multimodal fake real-estate listing detection (PeerJ CS) **[S]** https://peerj.com/articles/cs-2797 ; Siamese-network duplicate-house detection for short-term-rental compliance in Ireland **[S]** https://arxiv.org/pdf/2211.16617 | – | not opened |

**Honest read [A]:** within the pages I opened, none combines *photo reuse checking + independent address/name verification + cited evidence report* for **travel accommodation**. But absence on a marketing page is not proof of absence in the product, and I did not find/test GitHub projects systematically (I didn't search GitHub directly) **[?]**. Assume someone in the room may have a similar idea.

## 3. How original is it? What differentiates you?
- **Concept originality: low-to-moderate [A].** "AI scam checker for rentals" is a known genre, including a hackathon project **[V]** (Devpost).
- **Defensible differentiators (pick 3 for the pitch):**
  1. **Evidence, not vibes:** every claim links to a source the agent really retrieved (provenance check in code – 03 §12).
  2. **Four honest states** (verified / indicator / missing / inconclusive) and an explicit **INSUFFICIENT EVIDENCE** outcome; it refuses to accuse.
  3. **Photo forensics side-by-side** (stolen-photo check with the matched page), which the text-first competitors above don't show **[V per their pages]**.
  4. **Platform-agnostic input** (screenshots/pasted text): works for off-platform offers; avoids scraping terms issues (Airbnb §11.1 forbids bots/scrapers **[V]** https://www.airbnb.com/terms ; Booking's terms reportedly do too **[S]**).
  5. **Adaptive investigation** (it follows up on ambiguous matches).

## 4. Does the problem benefit from an *autonomous agent*?
**Partly. Be honest with the jury and with yourselves.** [A]
- A fixed script can do the happy path: reverse-search images → geocode address → web search the name.
- An agent adds value where the **next step depends on what was found**: (a) image match page belongs to another property → fetch it, compare, search that name; (b) address doesn't geocode → try name+city, fix spelling, search official site; (c) conflicting sources → seek a third; (d) a tool fails → choose an alternative or record MISSING; (e) decide when evidence is sufficient and stop.
- → The pitch line should be: *"A fixed pipeline checks the same things every time. StayGuard decides what to check next based on what it just found."* And the demo must **show** (a) or (b).

## 5. Competitiveness (≈300 participants)
- Facts: 900+ applied, 300 got a seat; 6-hour build; 14 jurors from Olostep, Parahelp, Philips, Al Jazeera, etc.; **only live demos scored**; judging criteria not published **[V/?]** (brutkasten, Luma).
- Sponsors you can legitimately leverage: Olostep (page reading) and Apify (Lens actor), both listed sponsors **[V]**; an Olostep person is on the jury **[V]** – a natural, honest tool choice, not a gimmick.
- **Assessment [A]:** a polished version has a fair chance to land in the upper group; winning the €1,500 main prize depends on factors I can't see (criteria, other teams, demo reliability). Many teams will build business-workflow agents; a consumer-protection agent with *visual proof* will stand out if it works live. Don't expect the Mazed challenge (needs a voice/video agent powered by Mazed **[V]**) – ignore it unless it becomes trivial.

## 6. Strongest live-demo effect [A]
1. The agent **finds the original page of a reused photo** and shows the two images side by side while the timeline says what it's doing.
2. A visible **second hop** ("match belongs to a different property → I'll check that page").
3. A **contradiction card** (listing says "city centre", geocode says 40 km away).
4. The final report that says **"what I couldn't verify"** – judges rarely see AI that admits limits.
Hard requirement: **at least one live-reliable case** (cached fallback labeled). See 07.

## 7. Biggest technical and practical risks

| Risk | Likelihood / impact [A] | Mitigation |
|---|---|---|
| Reverse image search returns nothing/garbage live | Medium / **Critical** | Choose test images with known public sources (Wikimedia Commons); Vision primary + Lens fallback + replay cache; measure partial-match behavior early |
| Google Cloud billing/credentials blocks B for >40 min | Medium / High | Decide at 12:20; if blocked use Apify Lens (needs public image URLs; 30–90 s/image **[V]**) |
| Grok API surprises (rate limits, base URL inconsistency, tool-call format) | Medium / High | Key smoke test 10:00–12:00; use xAI SDK; limits not documented **[V]** → backoff + cache |
| 300 people on the same Wi-Fi and API quotas | Medium / High | Phone hotspot, replay mode, low `max_steps` |
| LLM hallucinated evidence / accusing language | Medium / Critical for credibility | Provenance validation, deterministic scoring, forbidden words, report cites ledger ids only |
| False positives on legit properties (same photos on OTA + own site) | High if naive / High | `match_context` classification; same-domain/name → SAME_PROPERTY; test with a legit case |
| Scraping Booking/Airbnb | – | Not in MVP (see above) |
| Nominatim blocking / 1 req/s | Low / Medium | Lock + sleep + cache; policy **[V]** |
| Timeline overrun, integration chaos | High / High | Schemas first, checkpoints, freeze at 16:30 (05) |
| Legal/ethical: naming real businesses, using others' photos | Medium / High | Synthetic names; Wikimedia CC images with attribution; never show a real business as "risky"; disclaimer |
| Privacy of host/personal data | Low / Medium | Store nothing server-side; keep only in session; don't log personal data |

## 8. Is it achievable in 6 hours by a team new to agents?
**Yes for the narrowed MVP, no for the full feature list.** [A]
- Why yes: the agent loop is ~25 lines (04, loop logic tested against a fake chat), every tool is one API call, Streamlit gives you the UI quickly, you already know Python/CV/Streamlit.
- Why it can still fail: unknown API behavior (untested live), prompt tuning (agents are non-deterministic), three external services in the critical path.
- Rough effort [A]: intake+loop 1–1.5 h, three tools 2–2.5 h (parallel), evidence+scoring 1 h, UI 1.5–2 h (parallel), test/tune 1.5 h, demo prep 1 h → fits **only because work is parallel and scope is cut**. For 2 people, drop the items listed in 05 §5.
- **Rule:** if at 14:00 there is no end-to-end CLI run with two real tools, cut scope immediately (05 §8).

## 9. Recommendation
1. Build StayGuard as specified in 03 with the pitch: **"Evidence-based due diligence for any accommodation offer – it shows its sources and says what it could not verify."**
2. Keep 08 (alternative) as a mental fallback *only if* both reverse-image paths fail by 13:30 **and** you have ≥3 people; switching projects after 13:30 is usually worse than cutting scope. [A]
3. Ask the organizers the questions in 09 §7 (judging criteria and pre-12:00 code rules decide a lot).

## Unchecked / open
GitHub projects not systematically searched; competitor products beyond those listed not tested hands-on; accuracy of Google Web Detection on cropped/edited hotel photos not measured; Grok live behavior with our tools not tested; judging criteria unknown.
