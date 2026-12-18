"""Reverse image search via the Apify Google Lens actor.

The actor needs a public image URL. Demo cases use Wikimedia URLs.
Local uploads are stored in an Apify key-value store first.
"""
from __future__ import annotations

import re
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote, urlparse

from apify_client import ApifyClient

from ..cache import cached_call
from ..config import APIFY_IMAGE_STORE, APIFY_LENS_ACTOR, LENS_TIMEOUT_S, reload_env
from ..schemas import ToolResult
from ..state import InvestigationState

MAX_MATCHES = 8


def _run_status(run: object) -> str:
    if run is None:
        return ""
    if isinstance(run, dict):
        return str(run.get("status") or "")
    return str(getattr(run, "status", "") or "")


def commons_thumb_url(image_url: str) -> str | None:
    """Wikimedia originals are often blocked for bots. A 1280px thumb is the same photo."""
    parsed = urlparse(image_url)
    host = (parsed.hostname or "").lower()
    if host not in {"upload.wikimedia.org", "thumb.wikimedia.org"}:
        return None
    path = unquote(parsed.path)
    match = re.match(r"^/wikipedia/commons/(?:thumb/)?([0-9a-f])/([0-9a-f]{2})/([^/]+)", path)
    if not match:
        return None
    first, second, filename = match.groups()
    return (
        "https://thumb.wikimedia.org/wikipedia/commons/thumb/"
        f"{first}/{second}/{filename}/1280px-{filename}"
    )


def _dataset_id(run: object) -> str | None:
    if run is None:
        return None
    if isinstance(run, dict):
        return run.get("defaultDatasetId") or run.get("default_dataset_id")
    return getattr(run, "default_dataset_id", None) or getattr(run, "defaultDatasetId", None)


def _host_local_image(client: ApifyClient, image_id: str, path: str) -> str:
    """Upload a local file and return a public record URL."""
    store_info = client.key_value_stores().get_or_create(name=APIFY_IMAGE_STORE)
    store_id = store_info["id"] if isinstance(store_info, dict) else store_info.id
    store = client.key_value_store(store_id)
    # Public read is required so the Lens actor can download the file.
    try:
        store.update(general_access="ANYONE_WITH_ID_CAN_READ")
    except Exception:
        # If the account cannot change access, the later public URL check will fail clearly.
        pass
    suffix = Path(path).suffix.lower() or ".jpg"
    key = f"{image_id}{suffix}"
    content_type = "image/png" if suffix == ".png" else "image/jpeg"
    store.set_record(key, Path(path).read_bytes(), content_type=content_type)
    return store.get_record_public_url(key)


def _public_image_url(state: InvestigationState, image_id: str) -> str:
    existing = (state.image_urls.get(image_id) or "").strip()
    if existing:
        return existing
    local_path = state.images.get(image_id)
    if not local_path:
        raise ValueError(f"unknown image_id {image_id}")
    reload_env()
    from .. import config

    if not config.APIFY_TOKEN:
        raise ValueError("APIFY_TOKEN is missing, and this image has no public URL")
    client = ApifyClient(token=config.APIFY_TOKEN)
    hosted = _host_local_image(client, image_id, local_path)
    state.image_urls[image_id] = hosted
    return hosted


def _match_from_item(item: dict) -> dict | None:
    page_url = item.get("page_url") or item.get("pageUrl") or item.get("url")
    if not page_url:
        return None
    image_url = (
        item.get("resolved_image_url")
        or item.get("lens_thumbnail_url")
        or item.get("image_url")
        or item.get("imageUrl")
        or item.get("thumbnail")
        or ""
    )
    if not str(image_url).startswith(("http://", "https://")):
        image_url = ""
    return {
        "page_url": page_url,
        "page_title": item.get("title") or item.get("page_title") or item.get("pageTitle") or "",
        "match_type": "full",
        "image_url": image_url,
        "publisher": item.get("publisher") or "",
    }


def _live(state: InvestigationState, image_id: str) -> ToolResult:
    reload_env()
    from .. import config

    if not config.APIFY_TOKEN:
        return ToolResult(ok=False, error="APIFY_TOKEN is missing")
    image_url = _public_image_url(state, image_id)
    client = ApifyClient(token=config.APIFY_TOKEN)
    candidates = []
    thumb = commons_thumb_url(image_url)
    # Prefer the smaller Commons thumb: the original timed out in the first live run.
    if thumb:
        candidates.append(thumb)
    if image_url not in candidates:
        candidates.append(image_url)

    last_error = "reverse image search returned no usable result"
    for candidate in candidates:
        run = client.actor(APIFY_LENS_ACTOR).call(
            run_input={"imageUrls": [candidate], "resolve": True, "country": "AT"},
            run_timeout=timedelta(seconds=LENS_TIMEOUT_S),
            wait_duration=timedelta(seconds=LENS_TIMEOUT_S),
        )
        status = _run_status(run).upper()
        dataset_id = _dataset_id(run)
        if status and status not in {"SUCCEEDED", "READY"}:
            last_error = f"Apify run status {status}"
            continue
        if not dataset_id:
            last_error = "Apify run returned no dataset"
            continue
        matches = []
        source_urls = [image_url, candidate]
        rows = []
        for item in client.dataset(dataset_id).iterate_items():
            parsed = _match_from_item(item if isinstance(item, dict) else dict(item))
            if parsed:
                rows.append(parsed)
        # Prefer real destination pages over unresolved Google redirect links.
        rows.sort(key=lambda row: "google.com/goto" in (row.get("page_url") or ""))
        for parsed in rows:
            matches.append(parsed)
            source_urls.append(parsed["page_url"])
            if parsed["image_url"]:
                source_urls.append(parsed["image_url"])
            if len(matches) >= MAX_MATCHES:
                break
        if matches:
            return ToolResult(
                ok=True,
                data={
                    "provider": "apify-google-lens",
                    "n_full": len(matches),
                    "n_partial": 0,
                    "matches": matches,
                    "image_url": candidate,
                },
                source_urls=source_urls,
            )
        last_error = "Lens returned no matches"
    return ToolResult(ok=False, error=last_error, source_urls=[image_url])


def reverse_image_search(state: InvestigationState, image_id: str) -> dict:
    """Find public pages that contain this listing image."""
    try:
        if image_id not in state.images and image_id not in state.image_urls:
            return ToolResult(ok=False, error=f"unknown image_id {image_id}").model_dump()
        key_args = {"image": state.image_urls.get(image_id) or state.images.get(image_id)}
        result = cached_call("reverse_image_search", key_args, lambda: _live(state, image_id))
        state.add_seen(result.get("source_urls") or [])
        return result
    except Exception as exc:
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
