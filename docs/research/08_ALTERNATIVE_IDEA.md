# 08 – Alternative Project: "SightingCheck" (species-observation verification agent)

Tags: **[V]** I opened/fetched it · **[A]** my assessment · **[?]** unverified. Research for this idea was shallower than for StayGuard (one evening, one API actually queried).

## 1. The idea in one sentence
The user uploads a **photo + location + date** of an animal/plant. The agent works out which species it probably is, then checks **independently** whether that species is plausible there and then (known occurrence records, season), compares the photo with **reference photos of the candidate species**, and produces a cited report with a map: *plausible / unusual – needs expert review / insufficient evidence*. Unusual records (possible range expansion or invasive species) are the interesting output.

## 2. Why it fits the brief
- **Real problem:** citizen-science data (GBIF holds many `HUMAN_OBSERVATION` records **[V]** – seen in the API response) is only as good as its verification; wrong IDs and wrong locations pollute datasets, and unusual records are exactly what scientists want flagged. [A]
- **Event fit:** the Luma page explicitly names "life sciences, biology, chemistry, engineering" as areas for agents **[V]** https://luma.com/spacexai-vienna . That is a differentiator among many business-workflow agents. [A]
- **Genuine agent behavior:** the model decides which candidate species to verify, queries records, *widens or narrows* radius/season, tries the next candidate when the reference photos don't resemble the upload, and stops with "needs expert review" when evidence conflicts.
- **Strong visual demo:** photo next to reference photos, an occurrence **map** with the observation location, a timeline of tool calls, a final card.
- **Uses your skills:** image embeddings / retrieval (compare user photo against reference images with SigLIP/CLIP), plus Python/Streamlit. **[A]** Optional: this is where your retrieval experience gives a measurable edge.
- **Beginner-friendly agent loop:** same loop as in 04; same ledger/provenance/scoring ideas as 03.

## 3. APIs and tools (verified where marked)
| Component | Facts | Key/billing |
|---|---|---|
| **GBIF API** `https://api.gbif.org/` | Occurrence search `GET /v1/occurrence/search?scientificName=…&country=AT&mediaType=StillImage&limit=…` returned JSON with `results[]` including `media[0].identifier` (image URL), `decimalLatitude/Longitude`, `coordinateUncertaintyInMeters`, `eventDate`, `basisOfRecord`, record-level `license` **[V – I fetched this exact query]**. Species match `GET /v1/species/match?name=…` returned `usageKey`, `scientificName`, `rank`, `status`, `matchType`, `confidence` **[V]**. Docs: "most use … does not require authentication", HTTP 429 possible, set a User-Agent **[V]** https://techdocs.gbif.org/en/openapi/ | No key, no card |
| Grok vision + function calling | See 02 | credits on-site |
| Image embeddings (optional) | `open_clip_torch` or SigLIP via `transformers`; ~hundreds of MB model download, CPU is OK for ~20 images **[A, not measured]** | none (download tonight if allowed – it's a third-party model, not project code) |
| Streamlit + map | `st.map` (lat/lon DataFrame) or folium | none |
| Media licensing | Each GBIF media record carries license/rights info **[V]**; images are hosted on third-party sites (e.g. Flickr) **[V]** → show attribution, link to source, don't redistribute | – |

Not researched: iNaturalist API (login/OAuth may be needed), Pl@ntNet, eBird; existing apps (iNaturalist, Pl@ntNet, Merlin) exist from general knowledge **[A – not researched tonight]**, so "species ID from a photo" is **not** novel; the novelty is the *plausibility verification with cited records*.

## 4. Agent design (reuse of StayGuard architecture)
Tools: `identify_candidates(image)` (Grok vision → ≤3 candidate taxa with distinguishing features, structured output), `gbif_species_match(name)`, `gbif_occurrences(taxon_key, lat, lon, radius_km, months)`, `fetch_reference_images(taxon_key, n)`, `compare_embedding(user_image, ref_images)` (cosine similarity, top-k), `record_evidence(...)`. Evidence states and the provenance rule are the same as 03 (URL/gbifID must come from a tool result). Risk level → **Plausible / Unusual (review) / Insufficient evidence**, computed by rules (e.g. nearest record distance, same-season records, similarity rank). Stopping: same as 03 §10.

Guardrails: never present the ID as certain ("candidate"); don't support edible-mushroom or venomous-animal safety decisions (explicit disclaimer; choose demo organisms like birds, butterflies or plants); show GBIF record IDs as sources.

## 5. Feasibility in six hours [A]
Yes, slightly **easier on dependencies** than StayGuard: only Grok + GBIF (both documented, no card needed to call GBIF). Risky parts: (1) Grok's species ID quality – mitigated by treating it as a hypothesis; (2) reference-image downloads from third-party hosts (timeouts) – cache them; (3) embedding model download size/time – use a small model or skip embeddings and rely on a vision-model comparison. Team of 2–4 can reuse the schema/loop/UI plan from 03/05 almost 1:1.

Demo (2:30): Commons/GBIF-licensed photo of a species with a known range + a location where it is plausible → *Plausible*; second photo claimed at an implausible place/season → *Unusual – review* with the map showing the nearest records far away; honest "needs expert" result when the photo is blurry.

## 6. Comparison

| Criterion | **StayGuard** | **SightingCheck** |
|---|---|---|
| Originality | Concept known (scam checkers exist **[V]**); evidence discipline + photo forensics is the angle | "Species ID" is known; plausibility verification with cited records is the angle **[A]** |
| Real-world impact | Consumer protection; moderate frequency problem, relatable to every juror | Science data quality / invasive-species alerts; narrower audience, higher scientific value |
| Technical feasibility (6 h, new to agents) | Good; 3 external services in critical path | Good; 2 external services, no billing needed for GBIF |
| API dependencies | Grok, reverse-image (Google billing or Apify), Nominatim, Olostep | Grok, GBIF, optional embedding model |
| Implementation risk | **Medium-high:** reverse-image reliability + Google billing; platform scraping avoided by design | **Medium:** vision-ID quality, third-party image hosts, embedding download |
| Demo potential | High: side-by-side stolen photo, contradictions, "what we couldn't verify" | High: map + reference photo grid; calmer, more "science" |
| Use of your CV/ML strengths | Medium (hash/ORB/embeddings optional) | **High** (embedding retrieval is a core step) |
| Sponsor/challenge fit | Olostep + Apify natural; Mazed no | Olostep/Apify marginal; none of the paid challenges targeted |
| Beginner-friendliness | Good | Good (loop identical) |
| Risk of false accusations / reputational harm | Needs discipline (handled) | Low |

## 7. Recommendation
**Primary: StayGuard** – clearer consumer story, strong visual proof, uses sponsor tools naturally. **Fallback: SightingCheck** if (a) both reverse-image routes fail by ~13:30 **and** (b) the team has ≥3 people to restart cleanly; otherwise cut scope instead of switching. Don't prepare *code* for the alternative before 12:00 (see 09); preparing the *decision* is enough.
