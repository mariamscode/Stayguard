"""Compare a listing image with a candidate match using perceptual hash."""
from __future__ import annotations

import time
from io import BytesIO
from pathlib import Path

import httpx
import imagehash
from PIL import Image, ImageOps

from ..cache import cached_call
from ..config import RUNS_DIR, TOOL_TIMEOUT_S
from ..schemas import ToolResult
from ..security import validate_public_http_url
from ..state import InvestigationState

# Starting thresholds only. They are not measured accuracy numbers.
SAME_MAX = 6
SIMILAR_MAX = 12


def _download_image(url: str) -> Image.Image:
    current = url
    with httpx.Client(follow_redirects=False, timeout=TOOL_TIMEOUT_S) as client:
        for _ in range(5):
            validate_public_http_url(current, block_listing_sites=False)
            response = client.get(current, headers={"User-Agent": "StayGuard-Hackathon/0.1"})
            if response.status_code == 429:
                time.sleep(4)
                response = client.get(current, headers={"User-Agent": "StayGuard-Hackathon/0.1 (image compare)"})
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("location")
                if not location:
                    raise ValueError("redirect without Location header")
                current = str(httpx.URL(current).join(location))
                continue
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            if "image" not in content_type and not current.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                raise ValueError("candidate URL did not return an image")
            return Image.open(BytesIO(response.content)).convert("RGB")
    raise ValueError("too many redirects")


def _side_by_side(left: Image.Image, right: Image.Image, out_path: Path) -> None:
    height = 320
    left_r = ImageOps.contain(left, (420, height))
    right_r = ImageOps.contain(right, (420, height))
    canvas = Image.new("RGB", (left_r.width + right_r.width + 16, height), (255, 255, 255))
    canvas.paste(left_r, (0, (height - left_r.height) // 2))
    canvas.paste(right_r, (left_r.width + 16, (height - right_r.height) // 2))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="JPEG", quality=85)


def _verdict(distance: int) -> str:
    if distance <= SAME_MAX:
        return "same"
    if distance <= SIMILAR_MAX:
        return "similar"
    return "different"


def _listing_image(state: InvestigationState, image_id: str) -> Image.Image:
    local_path = state.images.get(image_id)
    if local_path and Path(local_path).exists():
        return Image.open(local_path).convert("RGB")
    remote = (state.image_urls.get(image_id) or "").strip()
    if remote:
        return _download_image(remote)
    raise ValueError(f"no local file or public URL for image_id {image_id}")


def _live(state: InvestigationState, image_id: str, candidate_image_url: str) -> ToolResult:
    listing = _listing_image(state, image_id)
    candidate = _download_image(candidate_image_url)
    distance = int(imagehash.phash(listing) - imagehash.phash(candidate))
    out_path = RUNS_DIR / "comparisons" / f"{image_id}_{abs(hash(candidate_image_url)) % 10_000_000}.jpg"
    _side_by_side(listing, candidate, out_path)
    return ToolResult(
        ok=True,
        data={
            "phash_distance": distance,
            "verdict": _verdict(distance),
            "side_by_side_path": str(out_path),
        },
        source_urls=[candidate_image_url],
    )


def compare_images(state: InvestigationState, image_id: str, candidate_image_url: str) -> dict:
    """Compare listing image_id with a candidate URL. Returns ToolResult and never raises."""
    try:
        if image_id not in state.images and image_id not in state.image_urls:
            return ToolResult(ok=False, error=f"unknown image_id {image_id}").model_dump()
        safe_url = validate_public_http_url(candidate_image_url, block_listing_sites=False)
        result = cached_call(
            "compare_images",
            {"image_id": image_id, "candidate_image_url": safe_url, "local": state.images.get(image_id)},
            lambda: _live(state, image_id, safe_url),
        )
        state.add_seen(result.get("source_urls") or [])
        return result
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
