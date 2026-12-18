# 09 – Preparation Checklist (tonight + tomorrow morning)

Legend: **[V]** verified in a source I opened · **[A]** my assessment · **[?]** unverified / ask the organizers.

## 0. The one rule that matters

The event page says nothing about code written before 12:00 (checked: https://luma.com/spacexai-vienna). Teams "lock" at 12:00; build runs 12:00–18:00. **[?]**
→ Treat everything below as *preparation* (accounts, installs, reading, toy exercises on unrelated examples). **Do not write StayGuard-specific code, prompts, schemas, test data or UI before 12:00**, and keep toy exercises out of the project repo. Ask the organizers (section 7) – if they say "prepared code is fine", you can relax this.

## 1. Register for (tonight, ~30 min)

| Service | Why | Needs card? | Do tonight? |
|---|---|---|---|
| xAI console (https://console.x.ai) | API key. Docs say: create account and **load it with credits**, then create a key **[V]** https://docs.grok.com/developers/quickstart | Probably yes for credits **[?]** | Create the account only. **Don't buy credits** – credits are handed out on-site ("all Grok models, Grok Build, Grok Bot and Mazed") **[V]** https://luma.com/spacexai-vienna . Ask how keys are distributed. |
| Olostep (https://www.olostep.com/dashboard) | Page → markdown scraping | No: 500 free credits, "No credit card" **[V]** https://www.olostep.com/apis/web-scraping-api | Yes (free, 2 min) |
| Apify (https://apify.com) | Ready-made scrapers/actors (Google Lens, geocoder) | Free plan = $5 monthly platform credit **[V]** (https://apify.com/thodor/google-lens-exact-matches) | Yes (free); don't start paid actors/trials |
| Google Cloud (Vision Web Detection) | Reverse image search | **Billing must be enabled** on the project **[V]** https://docs.cloud.google.com/vision/docs/detecting-web ; first 1,000 units/month free, then $3.50 / 1,000 **[V]** pricing page | **Decide, don't rush.** Only do it if someone already has a GCP billing account. Otherwise use Apify/Lens fallback (see 02). |
| GitHub | Shared repo | No | Create an empty private repo tomorrow at 12:00 |

Do **not**: buy SuperGrok, start paid trials, add cards to random services.

## 2. Install (tonight)

```bash
python --version          # 3.11–3.13 (a tutorial says the Olostep SDK needs 3.11–3.13 [S])
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install xai-sdk openai streamlit olostep apify-client google-cloud-vision requests pillow pydantic python-dotenv
```
Versions I could install in a test environment today: xai-sdk 1.21.0, openai 3.72.0, olostep 1.2.3, streamlit 1.68.0, apify-client 3.6.0, google-cloud-vision 3.16.0 **[V – installed OK]**.
Also: git, a code editor, a screen recorder (OBS or built-in), a hotspot-capable phone (Wi-Fi backup). Optional: `gcloud` CLI only if you decide on Google Vision.

## 3. Read (tonight, ~60 min total, in this order)

1. 04_AGENT_TUTORIAL.md (this folder) – the agent loop in one sitting.
2. xAI function calling: https://docs.grok.com/developers/tools/function-calling (redirects from docs.x.ai) **[V]**
3. xAI tools overview (web search etc.): https://docs.grok.com/developers/tools/overview **[V]**
4. Structured outputs: https://docs.grok.com/developers/model-capabilities/text/structured-outputs **[V]**
5. Image understanding: https://docs.grok.com/developers/model-capabilities/images/understanding **[V]**
6. 03_MVP_AND_ARCHITECTURE.md and 05_IMPLEMENTATION_PLAN.md (everyone).

## 4. Learn (tonight, allowed toy exercise, ~45 min, **unrelated to the project**)

Only after you have a key (or tomorrow at 10:00–12:00 while doors are open and credits are handed out – **that is the safest slot**):
- Send one request; define a toy tool `get_time()`; run the loop from 04 until the model calls it and answers.
- Do **not** reuse this code in the repo.

Concepts to be able to explain to each other: tool call vs. tool result · agent loop · stopping condition · structured output · evidence ledger (our design).

## 5. Configure

- `.env` file with `XAI_API_KEY`, `OLOSTEP_API_KEY`, `APIFY_TOKEN` (and Google credentials only if used). `.env` in `.gitignore`. Never paste keys into chat/Discord.
- Base URL: the SDK defaults to its own host (`api.x.ai`) **[V – read from package]**; the docs' OpenAI-SDK examples use `https://api.grok.com/v1` while the tools overview page still shows `https://api.x.ai/v1` **[V – docs inconsistent]**. If you use the OpenAI client, test both tomorrow in 2 minutes. This is the main reason I recommend the xAI SDK (no URL to guess).

## 6. Test tonight/tomorrow morning (no project code)

- [ ] Phone hotspot works with a laptop.
- [ ] `python -c "import xai_sdk, streamlit, olostep"` succeeds on every laptop.
- [ ] Olostep key works: one scrape of https://books.toscrape.com/ (a public scraping sandbox) → markdown printed.
- [ ] (If Google) Vision Web Detection on one **public-domain** image (e.g. a Wikimedia Commons photo) returns `pagesWithMatchingImages`.
- [ ] Nominatim: one request with a custom User-Agent; limit is 1 request/second **[V]** https://operations.osmfoundation.org/policies/nominatim/
- [ ] Everyone can open the same GitHub repo (create it at 12:00).

## 7. Ask the organizers (message tonight via Luma/Discord, else at the door)

1. Is code, a repo skeleton or prompts written **before 12:00** allowed? (Page is silent.)
2. Must the agent be built **on Grok models**, or may other APIs (e.g. Google Vision, other LLMs) be used for parts? What counts as "uses Grok"?
3. **Judging criteria** and weights (page: "coming soon") – and are demos live-only? (Press: only live demos are scored, no pitch decks **[V]** brutkasten.)
4. How are **credits** distributed (per team? amounts? when)? Do Olostep/Apify provide hackathon credits (they are sponsors **[V]**)?
5. Is a **recorded fallback video** acceptable if the network fails (clearly labeled)? Demo slot length?
6. Wi-Fi reliability / power / table setup; can we demo from our own laptop + projector adapter (USB-C/HDMI)?
7. Is the Mazed challenge limited to *voice/video call agents powered by Mazed* **[V]** – i.e. StayGuard does **not** qualify unless we add a voice/video part (see 07/08).
8. Team lock: can the team still change members after 12:00? (Page: teams lock at 12:00 **[V]**.)

## 8. Discuss as a team (tonight, 20 min)

- Roles for 2/3/4 people (05). Who owns: agent loop, tools, UI/demo, test data.
- Agree on the **fallback-first input**: user pastes listing text + uploads images; URL scraping is optional (see 02/03).
- Agree on wording: we never output "fraud/scam" as a verdict – only "risk indicators" and evidence status (see 03).
- Agree on the **feature freeze at 16:30** and who says "stop".
- Decide Plan B project (08) trigger: if by 13:30 no reverse-image tool works at all, switch scope, not project.

## 9. Tomorrow morning timeline

- 08:30 breakfast, charge everything, pack hotspot, chargers, adapters.
- 10:00 doors; collect credits/keys; ask the questions in section 7.
- 10:00–12:00 allowed: networking, team sync, key test with a toy request, read docs. No project code.
- 11:45 repo created (empty), `.env` distributed via a private channel.
- 12:00 start – follow 05_IMPLEMENTATION_PLAN.md.
