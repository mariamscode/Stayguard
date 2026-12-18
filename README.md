# StayGuard
Evidence-based due diligence agent for accommodation offers.

**Disclaimer:** Indicators, not proof. Always verify directly with the property or the platform. Never treat a result as a definitive "scam" or "safe" verdict.

## Pitch
[Watch the pitch](demo/StayGuard_Pitch.mp4)

## Quick start (after 12:00)
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill keys
streamlit run app.py
```

## What it does
- Accepts listing text + screenshots
- Checks a phone number and email locally (country, premium rates, email domain) and does not place a call
- Runs an agent loop that chooses tools (reverse image, geocode, page fetch, web/x search)
- Builds a provenance-checked evidence ledger
- Computes a deterministic risk level in Python
- Shows a live timeline, evidence cards and image pairs
- Explicitly lists what could not be verified

## Stack
- xai-sdk (Grok 4.7 / 4.3)
- Apify Google Lens (thodor/google-lens-exact-matches)
- Olostep
- Nominatim
- Streamlit

## Demo modes
- `STAYGUARD_MODE=live` (default)
- `STAYGUARD_MODE=replay` (uses cache/, always labeled)

## Team
A – Agent & scoring  
B – Tools  
C – UI, data, demo

Feature freeze: 16:30

## Built with Grok Build
- See [BUILD_LOG.md](BUILD_LOG.md)

## Docs
- Research pack: [docs/research/](docs/research/)
- Team plan: [docs/PLAN.md](docs/PLAN.md)
- Contract: `stayguard/schemas.py` is frozen after step 1. Change only after team agreement.
