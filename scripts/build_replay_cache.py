"""Write replay caches and Pillow variants. Safe to re-run; it does not call the network."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from stayguard.cache import cache_path
from stayguard.cases import case_dirs, load_case
from stayguard.intake import address_query, haversine_km, parse_listing_text, proximity_claims
from stayguard.security import wrap_untrusted
from stayguard.state import normalize_url
from stayguard.tools.geocode import nominatim_search_url

ROOT = Path(__file__).resolve().parent.parent
HUNDERT = "https://commons.wikimedia.org/wiki/File:Hundertwasserhaus_Wien.jpg"
SACHER_PAGE = "https://www.sacher.com/en/"

# Public-map points chosen so Kagraner Platz is about 6.8 km from Stephansdom.
POINTS = {
    "Philharmonikerstraße 4, 1010 Wien, Austria": {
        "display_name": "Philharmonikerstraße 4, 1010 Wien, Österreich",
        "lat": 48.20385,
        "lon": 16.36972,
    },
    "Kagraner Platz 1, 1220 Wien, Austria": {
        "display_name": "Kagraner Platz 1, 1220 Wien, Österreich",
        "lat": 48.2456,
        "lon": 16.4488,
    },
    "Stephansdom, Wien, Austria": {
        "display_name": "Stephansdom, Stephansplatz, 1010 Wien, Österreich",
        "lat": 48.208411,
        "lon": 16.37347,
    },
}


def _write(tool: str, args: dict, payload: dict) -> None:
    path = cache_path(tool, args)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _geocode(query: str) -> None:
    point = POINTS.get(query)
    url = nominatim_search_url(query)
    if point is None:
        data = {"results": [], "n": 0, "query": query}
    else:
        data = {
            "results": [
                {
                    "display_name": point["display_name"],
                    "lat": point["lat"],
                    "lon": point["lon"],
                    "osm_type": "node",
                    "category": "place",
                    "type": "yes",
                }
            ],
            "n": 1,
            "query": query,
        }
    _write(
        "geocode_address",
        {"address": " ".join(query.split())},
        {"ok": True, "data": data, "error": None, "source_urls": [url], "cached": True},
    )


def _lens(image_url: str, matches: list[dict]) -> None:
    sources: list[str] = []
    for match in matches:
        for key in ("page_url", "image_url"):
            value = match.get(key)
            if value and value not in sources:
                sources.append(value)
    _write(
        "reverse_image_search",
        {"image_url": normalize_url(image_url)},
        {
            "ok": True,
            "data": {"provider": "replay", "n_full": len(matches), "n_partial": 0, "matches": matches},
            "error": None,
            "source_urls": sources,
            "cached": True,
        },
    )


def _variants() -> None:
    source = ROOT / "data" / "testcases" / "02_fabricated" / "images" / "img_1.jpg"
    reused = ROOT / "data" / "testcases" / "03_reused" / "images"
    reused.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as raw:
        image = raw.convert("RGB")
        image.save(reused / "01_original.jpg", quality=90)
        ImageOps.mirror(image).save(reused / "02_mirror.jpg", quality=90)
        width, height = image.size
        image.crop((int(width * 0.1), int(height * 0.1), int(width * 0.9), int(height * 0.9))).save(
            reused / "03_crop.jpg",
            quality=90,
        )
        image.save(reused / "04_jpeg_recompress.jpg", format="JPEG", quality=40)
        ImageEnhance.Brightness(image).enhance(1.35).save(reused / "05_brightness.jpg", quality=90)
    contradiction = ROOT / "data" / "testcases" / "04_contradiction" / "images"
    contradiction.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, contradiction / "01_exterior.jpg")


def main() -> None:
    _variants()
    origin = POINTS["Stephansdom, Wien, Austria"]
    kagran = POINTS["Kagraner Platz 1, 1220 Wien, Austria"]
    km = haversine_km(origin["lat"], origin["lon"], kagran["lat"], kagran["lon"])
    print(f"Kagraner Platz to Stephansdom: {km:.2f} km")

    hundert_matches = [
        {
            "page_url": HUNDERT,
            "page_title": "Hundertwasserhaus Wien",
            "match_type": "full",
            "image_url": HUNDERT,
        },
        {
            "page_url": "https://en.wikipedia.org/wiki/Hundertwasserhaus",
            "page_title": "Hundertwasserhaus",
            "match_type": "full",
            "image_url": HUNDERT,
        },
    ]
    _lens(HUNDERT, hundert_matches)
    _lens(
        "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Wien.JPG",
        [
            {
                "page_url": "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Wien.JPG",
                "page_title": "Hotel Sacher Wien",
                "match_type": "full",
                "image_url": "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Wien.JPG",
            }
        ],
    )
    _lens(
        "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Vienna_Sept_2006_001.jpg",
        [
            {
                "page_url": "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Vienna_Sept_2006_001.jpg",
                "page_title": "Hotel Sacher Vienna",
                "match_type": "full",
                "image_url": "https://commons.wikimedia.org/wiki/File:Hotel_Sacher_Vienna_Sept_2006_001.jpg",
            }
        ],
    )

    page = (
        "Hotel Sacher Wien\n\n"
        "Philharmonikerstraße 4, 1010 Wien, Austria.\n"
        "Historic hotel beside the Vienna State Opera.\n"
        "Phone +43 1 514560. reservations@sacher.com\n"
    )
    final = normalize_url(SACHER_PAGE)
    _write(
        "fetch_page",
        {"url": final, "max_chars": 6000},
        {
            "ok": True,
            "data": {
                "title": "Hotel Sacher Wien",
                "markdown_excerpt": wrap_untrusted(page),
                "final_url": final,
            },
            "error": None,
            "source_urls": [final],
            "cached": True,
        },
    )

    seen_queries: set[str] = set()
    for case in case_dirs():
        listing = load_case(case)
        facts = parse_listing_text(listing.text)
        query = address_query(facts)
        if query:
            seen_queries.add(query)
        for _minutes, landmark in proximity_claims(listing.text):
            landmark_query = ", ".join(part for part in (landmark, facts.city or "", facts.country or "") if part)
            seen_queries.add(landmark_query)
    for query in sorted(seen_queries):
        _geocode(query)
        print("geocode", query)
    print(f"wrote {len(list((ROOT / 'cache').rglob('*.json')))} cache files")


if __name__ == "__main__":
    main()
