from PIL import Image
from PIL.TiffImagePlugin import IFDRational

from stayguard.agent import _merge_facts, run_agent
from stayguard.intake import parse_listing_text
from stayguard.listing_links import classify_url, payment_urls, platform_urls, subpage_urls
from stayguard.schemas import ListingFacts, ListingInput, ToolResult
from stayguard.security import wrap_untrusted
from stayguard.signals import detect_signals
from stayguard.state import InvestigationState
from stayguard.tools import REGISTRY
from stayguard.tools.photo_location import read_photo_location
from stayguard.tools.read_screenshot import read_screenshot


def _jpeg_with_gps(path, lat: float, lon: float) -> None:
    image = Image.new("RGB", (16, 16), "white")
    exif = image.getexif()
    gps = exif.get_ifd(0x8825)

    def rational(number: float):
        degrees = int(number)
        minutes_float = (number - degrees) * 60
        minutes = int(minutes_float)
        seconds = round((minutes_float - minutes) * 60, 4)
        return (IFDRational(degrees), IFDRational(minutes), IFDRational(seconds))

    gps[1] = "N" if lat >= 0 else "S"
    gps[2] = rational(abs(lat))
    gps[3] = "E" if lon >= 0 else "W"
    gps[4] = rational(abs(lon))
    image.save(path, exif=exif)


def test_payment_link_is_a_signal_and_platform_link_is_not():
    text = "Pay here https://paypal.me/host and the ad is https://www.booking.com/hotel/at/x"
    ids = {item.signal_id for item in detect_signals(text)}
    assert "off_platform_payment_link" in ids
    assert payment_urls(text) == ["https://paypal.me/host"]
    assert platform_urls(text) == ["https://www.booking.com/hotel/at/x"]
    assert classify_url("https://www.sacher.com/en/", "https://www.sacher.com/en/") == "property"
    assert detect_signals("Website: https://www.sacher.com/en/") == []


def test_photo_gps_is_read_locally(tmp_path):
    path = tmp_path / "shot.jpg"
    _jpeg_with_gps(path, 48.8566, 2.3522)
    state = InvestigationState()
    state.images["img_1"] = str(path)
    result = read_photo_location(state, "img_1")
    assert result["ok"] is True
    assert result["data"]["has_location"] is True
    assert abs(result["data"]["lat"] - 48.8566) < 0.02
    assert abs(result["data"]["lon"] - 2.3522) < 0.02


def test_screenshot_sidecar_fills_empty_facts(tmp_path):
    image = tmp_path / "listing.jpg"
    Image.new("RGB", (8, 8), "blue").save(image)
    image.with_suffix(".txt").write_text(
        "Name: Hofzimmer\nAddress: Testgasse 1\nCity: Wien\nHost: Ada\n",
        encoding="utf-8",
    )
    state = InvestigationState()
    state.images["img_1"] = str(image)
    result = read_screenshot(state, "img_1")
    assert result["data"]["method"] == "sidecar"
    assert result["data"]["fields"]["address"] == "Testgasse 1"
    merged = _merge_facts(ListingFacts(), parse_listing_text(result["data"]["text"]))
    assert merged.name == "Hofzimmer"
    assert merged.city == "Wien"


def test_property_page_alone_becomes_the_listing(monkeypatch):
    def fake_fetch(state, url, max_chars=6000):
        state.add_seen(["https://www.see-villa.eu/"])
        text = "Name: See Villa\nRooms for the night. Check-in from 15:00.\nPay here https://paypal.me/host"
        return ToolResult(
            ok=True,
            data={"markdown_excerpt": wrap_untrusted(text), "final_url": "https://www.see-villa.eu/"},
            source_urls=["https://www.see-villa.eu/"],
        ).model_dump()

    monkeypatch.setitem(REGISTRY, "fetch_page", fake_fetch)
    state = InvestigationState()
    events = list(run_agent(ListingInput(text="", optional_url="https://www.see-villa.eu/"), state))
    report = next(event.payload["report"] for event in events if event.type == "final")
    assert state.facts is not None and state.facts.name == "See Villa"
    assert "off_platform_payment_link" in state.facts.observed_signals
    assert not any(row.kind == "official_site_match" and row.status == "VERIFIED" for row in state.ledger)
    assert report["risk_level"] == "ELEVATED"


def test_subpage_urls_stay_on_the_same_site():
    chosen = subpage_urls(
        [
            "https://www.see-villa.eu/impressum",
            "https://www.see-villa.eu/kontakt",
            "https://www.see-villa.eu/zimmer",
            "https://www.booking.com/hotel/at/x",
            "https://evil.example/kontakt",
            "https://www.see-villa.eu/photo.jpg",
            "https://www.see-villa.eu/",
        ],
        "https://www.see-villa.eu/",
    )
    assert chosen == [
        "https://www.see-villa.eu/impressum",
        "https://www.see-villa.eu/kontakt",
    ]


def test_same_site_page_is_read_with_the_listing(monkeypatch):
    def fake_fetch(state, url, max_chars=6000):
        state.add_seen([url])
        if "impressum" in url:
            text = "Address: Seestrasse 4\nCity: Wien\nCountry: Austria"
            return ToolResult(
                ok=True,
                data={"markdown_excerpt": wrap_untrusted(text), "links": []},
                source_urls=[url],
            ).model_dump()
        return ToolResult(
            ok=True,
            data={
                "markdown_excerpt": wrap_untrusted("Name: See Villa\nPay here https://paypal.me/host"),
                "links": [
                    "https://www.see-villa.eu/impressum",
                    "https://www.booking.com/hotel/at/x",
                ],
            },
            source_urls=["https://www.see-villa.eu/"],
        ).model_dump()

    monkeypatch.setitem(REGISTRY, "fetch_page", fake_fetch)
    state = InvestigationState()
    events = list(run_agent(ListingInput(text="", optional_url="https://www.see-villa.eu/"), state))
    assert state.facts is not None
    assert state.facts.name == "See Villa"
    assert state.facts.address == "Seestrasse 4"
    assert state.facts.city == "Wien"
    assert not any("booking.com" in url for url in state.seen_urls)
    assert any("Also read 1 page" in event.text for event in events)
