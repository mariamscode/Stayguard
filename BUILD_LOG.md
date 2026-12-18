# Built with Grok Build

Log every meaningful Grok Build session. Judging weight: Use of Grok Build = 15%.

## Entries
- Time: 2026-12-18 afternoon
- What Grok Build did: Implemented the StayGuard agent, tools, scoring, Streamlit UI, browser extension, test cases and unit tests from the frozen contract and research pack.
- Prompt used: Build everything planned; ask if keys or facts are missing; do not invent; use simple comments.
- Result: Local MVP with live tools for Nominatim, Olostep and Apify.

- Time: 2026-12-18 late afternoon
- What Grok Build did: Switched the product from photo upload to an extension that reads the open listing page. Debugged the first live run: evidence kinds, Austrian postcodes, Lens timeouts, Google redirect URLs, and missing required checks.
- Prompt used: Fix every error until the live checks work, then push.
- Result: Case 01 finished as LOW_CONCERN. Case 02 finished as HIGH_CONCERN with an image_reuse risk indicator for a different building. Replay stays labeled in the UI.
