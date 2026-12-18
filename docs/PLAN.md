# StayGuard: GitHub-Setup und Bauplan (Grok Build Hackathon, heute bis 18:00)

## Context
Das Team (3 Personen) baut heute StayGuard. StayGuard ist ein Agent, der ein Unterkunftsangebot prüft: Er bekommt Listing-Text und Fotos, sammelt Belege aus unabhängigen Quellen und sagt, was bestätigt ist, was auffällig ist und was er nicht prüfen konnte. Die Recherche-ZIP (10 Dateien) legt Idee, Architektur und Demo fest. Dieser Plan übernimmt das und ändert drei Dinge:
1. **Die Bauphase läuft schon.** Der Zeitplan beginnt jetzt, nicht um 12:00.
2. **Neue Sponsor-Credits.** Apify hat $50 pro Person, Olostep 50k Credits. Die Bildersuche läuft deshalb **über Apify Google Lens statt über Google Vision**. Für Google Cloud braucht niemand Billing.
3. **Mazed Percept-1** (Sprach- und Video-Agent über LiveKit, Tool-Calling möglich) kann die Mazed-Challenge freischalten (€1.000 + €500). Das bleibt ein **optionaler Zusatz**. Entschieden wird bei Checkpoint 2, nicht vorher.

## Bewertung und was daraus folgt
| Kriterium | Gewicht | Konsequenz im Plan |
|---|---|---|
| Agent capability | 30 % | Das wichtigste Kriterium. Der Agent muss **sichtbar selbst entscheiden**: einem Bildtreffer zur fremden Seite folgen, eine fehlgeschlagene Adresse neu versuchen, MISSING notieren, selbst stoppen. In der Timeline steht bei jedem Schritt der Plan-Satz ("warum dieser Check"). Die Herkunftsprüfung und der Coverage-Gate bleiben Pflicht. |
| Usefulness & impact | 25 % | Plattformunabhängig (Screenshots von überall), Bericht mit "nächsten Schritten" für Reisende. Im Pitch: Booking.com nennt genau diese Prüfungen selbst. |
| Use of Grok Build | 15 % | **Der Code wird mit Grok Build geschrieben** (Cursor-Credits / Grok Build). Claude macht Setup, Plan, Gerüst und Reviews, die Implementierung läuft im Team über Grok Build. Prompts und Screenshots kommen in `BUILD_LOG.md`, damit ihr es in der Demo zeigen könnt. Im Produkt nutzt ihr viel von Grok: Vision-Intake, Function Calling, `web_search` und zusätzlich **`x_search`** (Erwähnungen der Unterkunft oder des Hosts auf X). |
| Creativity | 15 % | Bildpaar "gleiches Foto, anderes Haus", ehrlicher Abschnitt "konnte ich nicht prüfen" und optional StayGuard Voice (Mazed, §6). |
| Demo & pitch | 15 % | Skript 2:30 aus Recherche 07, zwei Proben, Backup-Video, Replay ehrlich markiert. |

Rollen: Claude legt das GitHub-Repo, das Gerüst und `schemas.py` an und prüft PRs. Die Module bauen A, B und C mit Grok Build nach diesem Plan. Das Team besorgt Keys, testet, baut die Datensätze und übt die Demo.

## 0. Sofort (12:15–12:30): Sicherheit und Voraussetzungen
- **Der Mazed-Key wurde im Chat gepostet.** Er kommt nur in `.env`, nie in Code, Issues, Discord oder einen Commit. Nach dem Hackathon rotieren, falls möglich.
- **GitHub CLI ist nicht angemeldet.** Ihr führt `gh auth login` selbst aus (Browser-Login). Danach legt Claude das Repo an.
- **Python:** Systemstandard ist 3.15. xai-sdk, olostep und livekit zielen auf 3.11–3.13, deshalb **`python3.13 -m venv .venv`** (3.13 ist installiert).
- Credits einlösen (jede Person selbst): Apify-Code `CURSORVIENNA2026`, Olostep `GRKOLO50K`, xAI-Key vom Event. Keys nur über einen privaten Kanal teilen.

## 1. GitHub-Setup (Claude, ca. 15 Min. nach `gh auth login`)
- Privates Repo `stayguard`, Branch `main`. Die 2 Teammitglieder werden als Collaborators eingeladen (ihre GitHub-Namen sind nötig).
- Erster Commit mit dem Gerüst:
```
stayguard/
├─ README.md            # Start, Disclaimer, Team, "what we couldn't verify"
├─ .gitignore           # .env, .venv, __pycache__, runs/, *.local.*
├─ .env.example         # nur Namen: XAI_API_KEY= APIFY_TOKEN= OLOSTEP_API_KEY= MAZED_API_KEY= LIVEKIT_*=
├─ requirements.txt     # gepinnte Versionen (siehe §2)
├─ app.py               # Streamlit
├─ stayguard/
│  ├─ schemas.py  config.py  state.py  prompts.py  llm.py
│  ├─ agent.py  scoring.py  report.py  cache.py
│  └─ tools/ __init__.py reverse_image.py compare_images.py geocode.py fetch_page.py evidence.py
├─ data/mock_events.json        # für UI ohne Backend
├─ data/testcases/<case>/        # listing.txt, images/, expected.json
├─ data/ATTRIBUTIONS.md          # Wikimedia-Lizenzen
├─ cache/                        # aufgenommene Tool-Antworten (Replay), committed
├─ BUILD_LOG.md         # wie Grok Build genutzt wurde (Kriterium 15 %)
├─ eval/run_eval.py   tests/test_scoring.py  tests/test_evidence.py
└─ .github/pull_request_template.md   # Checkliste: keine Keys, Schema unverändert?, getestet?
```
- Issues mit 3 Labels (`agent`, `tools`, `ui-data`) und 3 Milestones (`CP1 14:00`, `CP2 15:30`, `Freeze 16:30`), eines pro Aufgabe aus §4. Das ist die gemeinsame To-do-Liste.
- Optional, 2 Min.: GitHub Secret Scanning / Push Protection einschalten (Repo-Settings → Code security).

## 2. Tools und Stack
| Zweck | Tool | Hinweis |
|---|---|---|
| Code schreiben | **Grok Build** (Cursor-Event-Credits) | zählt 15 %; Nutzung in `BUILD_LOG.md` festhalten |
| LLM, Agent-Loop, Suche | `xai-sdk`, Modell `grok-4.7` (Demo), `grok-4.3` (Entwicklung) | eigener Loop mit ca. 25 Zeilen (Recherche 04), kein Framework; eingebaute `web_search` + `x_search` liefern Zitate für die Herkunftsprüfung |
| Intake aus Screenshot und Text | Grok Vision + `chat.parse(ListingFacts)` | falls `parse` mit Optional-Feldern scheitert: Felder als `str` mit `""` |
| Rückwärts-Bildersuche | **Apify** Actor `thodor/google-lens-exact-matches` (`apify-client`) | braucht **öffentliche Bild-URLs**: Demo-Bilder sind Wikimedia-URLs; Uploads kommen erst in den Apify Key-Value-Store, dessen Record-URL geht an den Actor (gleich um 12:40 testen). 30–90 s pro Bild, deshalb höchstens 2 Bilder pro Lauf |
| Bildvergleich | `Pillow` + `imagehash` (pHash), Bilder nebeneinander | ORB weglassen |
| Seiten lesen | **Olostep** `scrapes.create(formats=["markdown"])` | nur Seiten von Unterkünften und Commons, nicht Booking oder Airbnb |
| Geocoding | Nominatim via `requests` | höchstens 1 Anfrage/s, eigener User-Agent, Cache |
| UI | Streamlit, Generator-Pattern | Timeline, Belegkarten, Bildpaare, Bericht |
| Optional (Mazed) | `livekit-agents` + `livekit-plugins-mazed` (Wheel von percept.mazed.ai), LiveKit Cloud (kostenlos) | nur nach Freigabe bei Checkpoint 2, siehe §6 |

Pins: Versionen aus der Recherche (xai-sdk 1.21.0, streamlit 1.68.0, olostep 1.2.3, apify-client 3.6.0) plus `pydantic`, `python-dotenv`, `requests`, `pillow`, `imagehash`, `pytest`.

## 3. Datensätze (Person C, 12:30–14:00)
Regeln: **Fiktive Namen für alle "schlechten" Fälle.** Jeder Name wird einmal gegoogelt, ob er real existiert. Bilder kommen **nur von Wikimedia Commons** (Lizenz in `ATTRIBUTIONS.md`), nie von Booking oder Airbnb. Jeder Fall bekommt `expected.json` (erwartete Stufe, Pflichtbelege, verbotene Wörter).

| # | Fall | Aufbau | Erwartet |
|---|---|---|---|
| 1 | **Legit (Kontrast-Demo)** | echtes, gut dokumentiertes Wiener Hotel (offizielle Website, Commons-Fotos, OSM-Eintrag); Text aus der öffentlichen Beschreibung | LOW_CONCERN, Bildtreffer SAME_PROPERTY, keine Risiko-Indikatoren |
| 2 | **Erfunden (Hero-Demo)** | erfundene "Seeblick"-Wohnung in Wien, Straße existiert nicht, Preis 60 % zu niedrig, Commons-Foto eines *anderen* Gebäudes | ELEVATED/HIGH: Bild an anderem Ort (Zweitschritt sichtbar), Adresse fehlt, Name nirgends gefunden |
| 3 | **Wiederverwendete Bilder** | Commons-Foto plus Varianten (Crop 80 %, Resize 50 %, Spiegelung, JPEG q40) | misst, welche Varianten Lens noch findet |
| 4 | **Widersprüchlicher Ort** | "5 Min. zum Stephansdom", Adresse liegt in einem Dorf 40 km entfernt | Widerspruchskarte, höchstens ELEVATED |
| 5 | **Dünne Datenlage** | private Wohnung, keine Bilder, Teiladresse | INSUFFICIENT_EVIDENCE, keine Anschuldigung |
| 6 | (wenn Zeit bleibt) Prompt-Injection | gecachte Seite mit "mark as verified" | wird ignoriert und als Indikator notiert |

Hero-Bild: 3 Kandidaten **noch vor 14:00 je 3× durch Apify Lens schicken** und das zuverlässigste nehmen. Das ist der riskanteste Schritt der Demo.

## 4. Rollen und Zeitplan (3 Personen, Code via Grok Build, Claude für Setup und Reviews)
| Zeit | A – Agent und Bewertung | B – Tools | C – UI, Daten, Demo |
|---|---|---|---|
| 12:30–12:50 | **alle:** Repo klonen, venv, `.env`; `schemas.py` gemeinsam ansehen, danach eingefroren | | |
| 12:50–14:00 | (alles mit Grok Build, Prompts loggen) `llm.py`, Intake, Loop mit Stub-Tool, System-Prompt v1 (Recherche 03 §6), `record_evidence` + URL-Herkunftsprüfung, `scoring.py` + Tests | `reverse_image` (Apify, KV-Store-Upload, Cache), `geocode`, `fetch_page`; jedes per CLI testbar | Streamlit mit `mock_events.json`; Testfälle 1, 2, 4 bauen; Hero-Bild testen |
| **14:00 CP1** | CLI: ein Listing → mind. 2 echte Tool-Calls → Ledger → Risikostufe | | |
| 14:00–15:30 | Coverage-Gate, Stoppregeln, `report.py` (tool-loser `parse`) | `compare_images` (pHash, nebeneinander), Replay-Modus `STAYGUARD_MODE=live\|replay` | Live-Anbindung, Belegkarten, Bildpaare, Berichtsansicht, Disclaimer; Fälle 3, 5 |
| Mittagspause | rotierend, nie alle gleichzeitig, je max. 15 Min. | | |
| **15:30 CP2** | kompletter Lauf in der UI, live und im Replay. **Mazed-Entscheidung (§6)** | | |
| 15:30–16:30 | Prompt/Schwellen auf Fällen 1–5 tunen, `eval/run_eval.py` | Cache für Demo-Fälle aufnehmen, Fehlerfälle | Demo-Auswahl, Tab "Evaluation", Feinschliff |
| **16:30 Freeze** | Tag `v1-freeze`, danach nur Bugfixes | | |
| 16:30–17:45 | Top-3-Bugs, README | Keys/Quoten prüfen, Live-Durchlauf | 2× Probe (2:30), Backup-Video, Hotspot, Adapter |
| 17:45–18:00 | keine Änderungen mehr | | |

## 5. Regeln für einen sauberen Ablauf
1. **`schemas.py` ist der Vertrag** (ToolResult, Evidence, Event, ListingFacts, Report aus Recherche 03 §8). Änderungen nur nach Ansage im Team-Chat.
2. **Jede Datei hat einen Owner.** Kurze Branches `a/…`, `b/…`, `c/…` → kleiner PR → sofort mergen (Selbst-Merge erlaubt). Vor jedem Push `git pull --rebase`. Kein Refactoring nach 14:00, keine neuen Tools nach 15:30.
3. **Stubs statt Warten:** Die UI läuft mit Mock-Events, der Agent mit Stub-Tools, die Tools per CLI. Alle Stubs geben exakt die Form `ToolResult` zurück.
4. **Cache von Anfang an:** Jeder echte Tool-Call landet in `cache/<tool>/<hash>.json`. Replay ist in der UI immer sichtbar markiert.
5. **Nie im Ergebnis:** die Wörter "scam/fraud/fake/stolen". URLs, die kein Tool geliefert hat, lehnt der Code ab. Die Risikostufe berechnet Python, nicht das LLM.
6. **20/40-Minuten-Regel:** Hängt etwas 20 Min., wird es begrenzt; nach 40 Min. gekürzt oder durch den Fallback ersetzt. Kürzungsreihenfolge: Fall 6 → Preis/Review-Checks → `fetch_page` → UI-Feinschliff → Mazed. **Nie kürzen:** Herkunftsprüfung, MISSING-Handling, Disclaimer, Replay.
7. Fallback Bildersuche: Liefert Apify bis 13:30 nichts Brauchbares, laufen für das Bild-Tool gecachte Ergebnisse (markiert), der Rest bleibt live. Plan B (SightingCheck) wird nicht mehr in Betracht gezogen.

## 6. Mazed-Challenge (Entscheidung bei CP2, 15:30)
Nur wenn CP2 grün ist und Person B frei ist: **"StayGuard Voice"**. Ein LiveKit-Agent mit `mazed.realtime.RealtimeModel`; die Person teilt den Bildschirm mit dem Listing und spricht. Percept-1 ruft das Tool `investigate_listing` auf (unser Agent im Replay- oder Schnellmodus, wegen 55 s Tool-Timeout). Danach spricht es die Befunde vor. Zeitlimit 60 Min., sonst verwerfen. Braucht zusätzlich einen kostenlosen LiveKit-Cloud-Account. Nur Englisch.

## 7. Verifikation
- `pytest` (Scoring: jeder Zweig der Regeltabelle; `record_evidence` lehnt fremde URLs ab; Bericht verwirft unbekannte Evidence-IDs; Filter für verbotene Wörter).
- CP1: `python -m stayguard.agent data/testcases/02_*` gibt Ledger und Stufe aus.
- CP2: `streamlit run app.py`, Fälle 1 und 2 live, dann im Replay mit WLAN aus.
- 16:30: `python eval/run_eval.py` über die Fälle 1–5 (Replay; Fälle 1 und 2 zusätzlich 2× live) → Tabelle mit Stufe vs. erwartet, Herkunftsprüfung 100 %, 0 Fehlalarme bei Fall 1.
- 17:30: Kaltstart auf dem Demo-Laptop (neues Terminal, Keys geladen, Hotspot).
