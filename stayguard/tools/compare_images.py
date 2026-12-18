"""Perceptual-hash comparison, including a mirrored copy of the listing image."""
from __future__ import annotations

import tempfile
import uuid
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps

from .. import config
from ..schemas import ToolResult
from ..security import assert_public_url, static_block_reason
from ..state import InvestigationState, normalize_url

try:
    import imagehash
except ImportError:  # pragma: no cover
    imagehash = None


def _allowed_local(path: Path, state: InvestigationState) -> bool:
    try:
        resolved = path.resolve()
    except OSError:
        return False
    known = {Path(item).resolve() for item in state.images.values() if item}
    if resolved in known:
        return True
    roots = [
        config.DATA_DIR.resolve(),
        config.RUNS_DIR.resolve(),
        Path(tempfile.gettempdir()).resolve(),
    ]
    return any(resolved == root or root in resolved.parents for root in roots)


def _resolve_local(state: InvestigationState, image_id: str, candidate: str) -> Path | None:
    raw = (candidate or "").strip()
    if not raw:
        return None
    direct = Path(raw)
    if direct.is_file() and _allowed_local(direct, state):
        return direct
    parsed = urlparse(raw)
    if parsed.scheme == "file":
        file_path = Path(parsed.path)
        if file_path.is_file() and _allowed_local(file_path, state):
            return file_path
    if parsed.scheme in {"http", "https"}:
        wanted = normalize_url(raw)
        alternatives: list[Path] = []
        for other_id, other_url in state.image_urls.items():
            if normalize_url(other_url) != wanted:
                continue
            local = state.images.get(other_id)
            if not local:
                continue
            path = Path(local)
            if not path.is_file():
                continue
            if other_id == image_id:
                alternatives.append(path)
            else:
                alternatives.insert(0, path)
        if alternatives:
            alternatives.sort(key=lambda item: item.name)
            # Prefer the earliest numbered sibling (01_original) over the image under test.
            others = [path for path in alternatives if path != Path(state.images.get(image_id, ""))]
            if others:
                return sorted(others, key=lambda item: item.name)[0]
            return alternatives[0]
    return None


def _open_image(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGB")


def _download(url: str) -> Image.Image:
    blocked = static_block_reason(url) or assert_public_url(url)
    if blocked:
        raise ValueError(blocked)
    response = requests.get(
        url,
        timeout=config.TOOL_TIMEOUT_S,
        headers={"User-Agent": config.get_settings().user_agent},
    )
    response.raise_for_status()
    return Image.open(BytesIO(response.content)).convert("RGB")


def _verdict(distance: int) -> str:
    if distance <= 6:
        return "same"
    if distance <= 12:
        return "similar"
    return "different"


def _side_by_side(left: Image.Image, right: Image.Image) -> str:
    config.RUNS_DIR.mkdir(parents=True, exist_ok=True)

    def fit(image: Image.Image) -> Image.Image:
        copy = image.copy()
        copy.thumbnail((360, 240))
        return copy

    a, b = fit(left), fit(right)
    canvas = Image.new("RGB", (a.width + b.width + 8, max(a.height, b.height)), "white")
    canvas.paste(a, (0, 0))
    canvas.paste(b, (a.width + 8, 0))
    dest = config.RUNS_DIR / f"pair_{uuid.uuid4().hex[:10]}.jpg"
    canvas.save(dest, format="JPEG", quality=85)
    return str(dest)


def compare_images(state: InvestigationState, image_id: str, candidate_image_url: str) -> dict:
    """Hash the listing image and its mirror against the candidate. Never raises."""
    try:
        if imagehash is None:
            return ToolResult(ok=False, error="imagehash is not installed").model_dump()
        local_path = state.images.get(image_id)
        if not local_path or not Path(local_path).is_file():
            return ToolResult(ok=False, error=f"unknown image_id: {image_id}").model_dump()
        listing = _open_image(Path(local_path))
        candidate_path = _resolve_local(state, image_id, candidate_image_url)
        if candidate_path is not None:
            candidate = _open_image(candidate_path)
        elif config.replay():
            return ToolResult(
                ok=False,
                error="replay has no local candidate image",
                cached=True,
            ).model_dump()
        else:
            candidate = _download(candidate_image_url)
        listing_hash = imagehash.phash(listing)
        mirrored_hash = imagehash.phash(ImageOps.mirror(listing))
        candidate_hash = imagehash.phash(candidate)
        distance = min(listing_hash - candidate_hash, mirrored_hash - candidate_hash)
        pair = _side_by_side(listing, candidate)
        source = candidate_image_url if urlparse(candidate_image_url).scheme in {"http", "https"} else ""
        if source:
            state.add_seen([source])
        return ToolResult(
            ok=True,
            data={
                "phash_distance": int(distance),
                "orb_inliers": 0,
                "verdict": _verdict(int(distance)),
                "side_by_side_path": pair,
                "mirror_checked": True,
            },
            source_urls=[normalize_url(source)] if source else [],
            cached=config.replay(),
        ).model_dump()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}", cached=config.replay()).model_dump()
