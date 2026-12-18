"""Reverse image search via Apify Google Lens. Replay never calls Apify."""
from __future__ import annotations

import hashlib
from pathlib import Path

from .. import config
from ..cache import cached_call
from ..schemas import ToolResult
from ..security import static_block_reason
from ..state import InvestigationState, normalize_url


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _public_url_for_local(path: Path, token: str) -> str:
    """Upload a local image to the Apify key-value store and return its record URL."""
    from apify_client import ApifyClient

    client = ApifyClient(token)
    store = client.key_value_stores().get_or_create(name="stayguard-images")
    store_id = store["id"]
    key = f"stayguard-{_file_sha256(path)[:16]}"
    client.key_value_store(store_id).set_record(key, path.read_bytes())
    return f"https://api.apify.com/v2/key-value-stores/{store_id}/records/{key}"


def _live(image_url: str) -> dict:
    settings = config.get_settings()
    if not settings.apify_token:
        return ToolResult(ok=False, error="APIFY_TOKEN is not set").model_dump()
    blocked = static_block_reason(image_url)
    if blocked:
        return ToolResult(ok=False, error=blocked).model_dump()
    from apify_client import ApifyClient

    client = ApifyClient(settings.apify_token)
    run = client.actor(settings.apify_lens_actor).call(
        run_input={"imageUrls": [image_url], "urls": [image_url]},
        timeout_secs=config.APIFY_TIMEOUT_S,
    )
    dataset_id = (run or {}).get("defaultDatasetId")
    matches = []
    sources: list[str] = []
    if dataset_id:
        for row in client.dataset(dataset_id).iterate_items():
            if not isinstance(row, dict):
                continue
            page_url = row.get("page_url") or row.get("url") or row.get("link") or ""
            if not page_url:
                continue
            image = row.get("image_url") or row.get("thumbnail") or image_url
            matches.append(
                {
                    "page_url": page_url,
                    "page_title": row.get("title") or row.get("page_title") or "",
                    "match_type": "full",
                    "image_url": image,
                }
            )
            sources.append(page_url)
            if image:
                sources.append(str(image))
            if len(matches) >= 8:
                break
    return ToolResult(
        ok=True,
        data={"provider": "apify-google-lens", "n_full": len(matches), "n_partial": 0, "matches": matches},
        source_urls=sources,
    ).model_dump()


def reverse_image_search(state: InvestigationState, image_id: str) -> dict:
    """Find public pages that contain this listing image. Never raises."""
    try:
        investigated = state.extra.setdefault("reverse_image_ids", [])
        if image_id not in investigated and len(investigated) >= config.MAX_IMAGES:
            return ToolResult(ok=False, error=f"at most {config.MAX_IMAGES} images per run").model_dump()
        if image_id not in state.images and image_id not in state.image_urls:
            return ToolResult(ok=False, error=f"unknown image_id: {image_id}").model_dump()
        image_url = state.image_urls.get(image_id, "")
        if image_url:
            cache_args: dict = {"image_url": normalize_url(image_url)}
            live_url = image_url
        else:
            path = Path(state.images.get(image_id, ""))
            if not path.is_file():
                return ToolResult(ok=False, error=f"image file missing for {image_id}").model_dump()
            cache_args = {"image_sha256": _file_sha256(path)}
            live_url = ""

        def live() -> dict:
            target = live_url
            if not target:
                settings = config.get_settings()
                if not settings.apify_token:
                    return ToolResult(ok=False, error="APIFY_TOKEN is not set").model_dump()
                target = _public_url_for_local(Path(state.images[image_id]), settings.apify_token)
            return _live(target)

        result = cached_call("reverse_image_search", cache_args, live)
        state.add_seen(result.get("source_urls") or [])
        if image_id not in investigated:
            investigated.append(image_id)
        return result
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
