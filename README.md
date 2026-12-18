# StayGuard

StayGuard checks an accommodation offer before you pay. Paste the listing, add photos or a PDF, or give the property's own website. It reports risk indicators you can verify yourself.

**Indicators, not proof.** Check the result with the property before you pay.

## Pitch

<video src="https://github.com/mariamscode/Stayguard/raw/main/demo/StayGuard_Pitch.mp4" controls>
  <a href="demo/StayGuard_Pitch.mp4">Watch the pitch</a>
</video>

[![StayGuard pitch](demo/pitch-poster.jpg)](demo/StayGuard_Pitch.mp4)

One minute and forty seconds. The picture opens the same video.

## What you give it

One input at a time:

- **Paste text** — the listing copy
- **Photos or PDF** — room photos or a saved page
- **Website** — the property's own site

Booking, Airbnb, Vrbo, Expedia, Agoda, and Tripadvisor stay closed. The check uses the text you pasted, the photos, and the property's own website.

## How a check works

1. **Read the input.** A website is used when the page is that stay. A shop, an empty domain, or a different hotel stops the check and asks for the property's own site or the listing text. If the listing and the website name a different place or city, that shows up as an input problem.
2. **Collect evidence.** Phone numbers and email addresses are checked on your machine. No call is placed. Photos can be searched for other uses. An address is geocoded. The property site is read for the name, address, phone, email, legal entity, and imprint. Every finding keeps its source.
3. **Write the findings in English.** Quotes stay in the original language, with an English translation beside them. The model describes what it found. Python sets the risk level from the evidence.
4. **Show the result.** The screen leads with the assessment, then what supports the listing, what to pay attention to, input problems, checks that did not finish, and the next step.

The level follows fixed rules. Two or more strong payment warnings are high concern. If that same run also has confirmed facts, the level stays elevated. One strong warning, or two moderate warnings, is elevated. Low concern needs no warnings and confirmed facts from two different websites. Anything thinner is not enough evidence. A photo GPS match and the property site confirming itself do not count as confirmed facts.

## Run it

The app opens in **replay**. Replay repeats saved tool results and is labeled on screen. It needs no API keys.

Windows:

```bat
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

For a live check, copy `.env.example` to `.env` and add your own keys. `XAI_API_KEY` is a Grok API key. Photo search uses `APIFY_TOKEN`. Page fetch uses Olostep when `OLOSTEP_API_KEY` is set, and a direct request otherwise. Choose **live** in the sidebar.

### Chrome extension

The extension reads the tab that is already open and sends the text and room photos to the app.

1. In one terminal, run `python extension/bridge.py`. It should print `http://127.0.0.1:8510/snapshot`.
2. Start the app, as above.
3. Open `chrome://extensions`, turn on Developer mode, and load the `extension/` folder.
4. Open a normal https page, click the StayGuard icon, then **Check this page**. The badge shows OK.
5. In the app, choose the example **Open page**, then **Check this listing**.

## Stack

Streamlit, Grok through the xAI SDK, Apify Google Lens, Olostep, Nominatim, and a Chrome extension on `127.0.0.1:8510`.
