import os
from pathlib import Path

from PIL import Image, ImageOps

from stayguard import config
from stayguard.cache import cached_call
from stayguard.config import get_settings
from stayguard.schemas import ToolResult
from stayguard.security import extract_pdf_text, save_upload, static_block_reason
from stayguard.state import InvestigationState
from stayguard.tools.compare_images import compare_images


def test_blocks_private_and_platform_urls():
    assert static_block_reason("http://127.0.0.1/admin")
    assert static_block_reason("http://10.1.2.3/")
    assert static_block_reason("http://169.254.169.254/latest")
    assert static_block_reason("http://localhost/page")
    assert static_block_reason("javascript:alert(1)")
    assert static_block_reason("file:///c:/windows")
    assert static_block_reason("https://www.booking.com/hotel/at/example")
    assert static_block_reason("https://www.airbnb.com/rooms/1")
    assert static_block_reason("https://www.sacher.com/en/") is None


def test_upload_accepts_png_and_rejects_text(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    image_path = tmp_path / "tiny.png"
    Image.new("RGB", (8, 8), "white").save(image_path)
    saved = save_upload("my photo.png", image_path.read_bytes())
    assert saved.suffix == ".png"
    assert saved.exists()
    try:
        save_upload("notes.txt", b"hello")
    except ValueError as exc:
        assert "JPEG" in str(exc)
    else:
        raise AssertionError("text upload should fail")


def _pdf_with_text(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    chunks = [b"%PDF-1.4\n"]
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in chunks))
        chunks.append(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_at = sum(len(part) for part in chunks)
    xref = [f"xref\n0 {len(objects) + 1}\n".encode(), b"0000000000 65535 f \n"]
    for offset in offsets[1:]:
        xref.append(f"{offset:010d} 00000 n \n".encode())
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    )
    return b"".join(chunks + xref + [trailer])


def test_pdf_upload_text_is_read(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    saved = save_upload("listing.pdf", _pdf_with_text("Name: See Villa"))
    assert saved.suffix == ".pdf"
    assert "See Villa" in extract_pdf_text(saved)


def test_mirror_distance_is_zero(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path)
    original = tmp_path / "original.png"
    mirrored = tmp_path / "mirror.png"
    image = Image.new("RGB", (48, 32), "white")
    for x in range(10):
        image.putpixel((x, 4), (10, 20, 200))
    image.save(original)
    ImageOps.mirror(image).save(mirrored)
    state = InvestigationState()
    state.images["img_1"] = str(mirrored)
    result = compare_images(state, "img_1", str(original))
    assert result["ok"] is True
    assert result["data"]["phash_distance"] == 0
    assert result["data"]["verdict"] == "same"


def test_mode_is_read_at_call_time(monkeypatch):
    monkeypatch.setenv("STAYGUARD_MODE", "replay")
    assert get_settings().mode == "replay"
    monkeypatch.setenv("STAYGUARD_MODE", "live")
    assert get_settings().mode == "live"
    assert os.environ["STAYGUARD_MODE"] == "live"


def test_replay_cache_does_not_call_live(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    monkeypatch.setenv("STAYGUARD_MODE", "live")
    called = {"live": 0}

    def live():
        called["live"] += 1
        return ToolResult(ok=True, data={"n": 1}, source_urls=["https://example.com/a"]).model_dump()

    first = cached_call("geocode_address", {"address": "Wien"}, live)
    assert first["cached"] is False
    assert called["live"] == 1
    monkeypatch.setenv("STAYGUARD_MODE", "replay")
    second = cached_call("geocode_address", {"address": "Wien"}, live)
    assert second["cached"] is True
    assert second["ok"] is True
    assert called["live"] == 1
    miss = cached_call("geocode_address", {"address": "missing"}, live)
    assert miss["ok"] is False
    assert miss["cached"] is True
    assert called["live"] == 1
