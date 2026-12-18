"""Tool registry: xAI tool list + dispatch dict.

Every tool returns ToolResult.model_dump() and must not raise to the caller.
`check_contact` is local only: it never places a phone call.
"""
from __future__ import annotations

import inspect

from ..schemas import ToolResult
from ..state import InvestigationState
from .check_contact import check_contact
from .compare_images import compare_images
from .evidence import record_evidence
from .fetch_page import fetch_page
from .geocode import geocode_address
from .photo_location import read_photo_location
from .read_screenshot import read_screenshot
from .reverse_image import reverse_image_search

TOOLS: list[dict] = [
    {
        "name": "reverse_image_search",
        "description": "Search the public web for pages that contain this listing image.",
        "parameters": {
            "type": "object",
            "properties": {"image_id": {"type": "string"}},
            "required": ["image_id"],
        },
    },
    {
        "name": "compare_images",
        "description": "Compare a listing image with a candidate image URL using a perceptual hash and its mirror.",
        "parameters": {
            "type": "object",
            "properties": {
                "image_id": {"type": "string"},
                "candidate_image_url": {"type": "string"},
            },
            "required": ["image_id", "candidate_image_url"],
        },
    },
    {
        "name": "geocode_address",
        "description": "Look up an address with OpenStreetMap Nominatim.",
        "parameters": {
            "type": "object",
            "properties": {"address": {"type": "string"}},
            "required": ["address"],
        },
    },
    {
        "name": "fetch_page",
        "description": "Read a permitted public web page as text. Refuses booking platforms and private hosts.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "max_chars": {"type": "integer"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "read_photo_location",
        "description": "Read GPS coordinates stored in a listing photo, if the file still has them.",
        "parameters": {
            "type": "object",
            "properties": {"image_id": {"type": "string"}},
            "required": ["image_id"],
        },
    },
    {
        "name": "read_screenshot",
        "description": "Read listing text from a screenshot. Does not open Booking or Airbnb.",
        "parameters": {
            "type": "object",
            "properties": {"image_id": {"type": "string"}},
            "required": ["image_id"],
        },
    },
    {
        "name": "check_contact",
        "description": (
            "Check a listing phone number and email locally for country consistency, "
            "premium numbers, and whether the email domain matches the property website. "
            "Does not place a call."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "phone": {"type": "string"},
                "email": {"type": "string"},
            },
            "required": [],
        },
    },
    {
        "name": "record_evidence",
        "description": "Save one finding. Every source_url must already be in seen_urls.",
        "parameters": {
            "type": "object",
            "properties": {
                "kind": {"type": "string"},
                "status": {"type": "string"},
                "claim": {"type": "string"},
                "source_urls": {"type": "array", "items": {"type": "string"}},
                "strength": {"type": "string"},
                "match_context": {"type": "string"},
                "image_id": {"type": "string"},
                "missing_reason": {"type": "string"},
            },
            "required": ["kind", "status", "claim", "source_urls", "strength"],
        },
    },
]

REGISTRY: dict[str, callable] = {
    "reverse_image_search": reverse_image_search,
    "compare_images": compare_images,
    "geocode_address": geocode_address,
    "fetch_page": fetch_page,
    "read_photo_location": read_photo_location,
    "read_screenshot": read_screenshot,
    "check_contact": check_contact,
    "record_evidence": record_evidence,
}


def call_tool(state: InvestigationState, name: str, args: dict | None = None) -> dict:
    """Dispatch one client-side tool. Unknown tools and crashes become ok=False."""
    fn = REGISTRY.get(name)
    if fn is None:
        return ToolResult(ok=False, error=f"unknown tool: {name}").model_dump()
    try:
        allowed = set(inspect.signature(fn).parameters) - {"state"}
        kwargs = {key: value for key, value in (args or {}).items() if key in allowed}
        return fn(state, **kwargs)
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
