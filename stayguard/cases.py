"""Load a labeled test case from data/testcases/<case>/."""
from __future__ import annotations

import re
from pathlib import Path

from . import config
from .schemas import ListingInput

_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def case_dirs(root: Path | None = None) -> list[Path]:
    base = root or config.TESTCASES_DIR
    if not base.exists():
        return []
    return sorted(path for path in base.iterdir() if path.is_dir() and (path / "listing.txt").exists())


def load_case(path: Path) -> ListingInput:
    text = (path / "listing.txt").read_text(encoding="utf-8")
    images_dir = path / "images"
    image_paths: list[str] = []
    if images_dir.exists():
        image_paths = [
            str(image)
            for image in sorted(images_dir.iterdir())
            if image.is_file() and image.suffix.lower() in _IMAGE_SUFFIXES
        ]
    url_file = path / "image_urls.txt"
    image_urls: list[str] = []
    if url_file.exists():
        image_urls = [
            line.strip()
            for line in url_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
    website = None
    match = re.search(r"^Website:\s*(\S+)", text, re.MULTILINE)
    if match:
        website = match.group(1).strip()
    return ListingInput(
        text=text,
        image_paths=image_paths,
        image_urls=image_urls,
        optional_url=website,
        case_id=path.name,
    )
