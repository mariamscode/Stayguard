# StayGuard
Evidence-based due diligence agent for accommodation offers.

**Disclaimer:** Indicators, not proof. Always verify directly with the property or the platform. Never treat a result as a definitive verdict.

## Demo video
77-second walkthrough: the trap, the Chrome extension on an open listing, Hotel Sacher at low concern, then a labeled synthetic listing at high concern. Tool results in the synthetic part are replayed.

[Watch the demo](demo/stayguard-voice.mp4)

## Quick start
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill keys locally; never commit .env
python extension/bridge.py
streamlit run app.py
```

Load the Chrome extension:
1. Open `chrome://extensions`
2. Turn on Developer mode
3. Click **Load unpacked** and choose the `extension/` folder
4. Open a listing page, click the StayGuard icon, then **Send page to StayGuard**
5. In the app, click **Check this page**

CLI:
```bash
python -m stayguard.agent data/testcases/02_fabricated
```

## What it does
- A browser extension reads the listing page that is already open: text, image URLs, phone and page URL
- The server does not fetch Booking or Airbnb pages
- Runs an agent loop that chooses tools (reverse image, geocode, page fetch, web/x search)
- Builds a provenance-checked evidence ledger
- Computes a deterministic risk level in Python
- Shows a live timeline, evidence cards and image pairs
- Explicitly lists what could not be verified

## Stack
- xai-sdk (Grok 4.7 / 4.3)
- Apify Google Lens (`thodor/google-lens-exact-matches`)
- Olostep scrapes
- Nominatim
- Streamlit
- Chrome extension + local inbox on `127.0.0.1:8510`

## Demo modes
- `STAYGUARD_MODE=live` (default)
- `STAYGUARD_MODE=replay` (uses `cache/`, always labeled)

Judges do not need our keys in the repo. For a live run, put your own keys in `.env`. Replay uses recorded tool outputs and is marked in the UI.

## Test cases
- `data/testcases/01_legit`: Hotel Sacher Vienna
- `data/testcases/02_fabricated`: synthetic listing, labeled `SYNTHETIC TEST LISTING`

Image credits: [data/ATTRIBUTIONS.md](data/ATTRIBUTIONS.md)

## Built with Grok Build
- See [BUILD_LOG.md](BUILD_LOG.md)

## Docs
- Research pack: [docs/research/](docs/research/)
- Team plan: [docs/PLAN.md](docs/PLAN.md)
- Contract: `stayguard/schemas.py` is frozen after step 1. Change only after team agreement.
