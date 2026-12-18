"""Tool registry: xAI tool list + dispatch dict. Owner: B.

Every tool returns ToolResult.model_dump() and must not raise to the caller.
"""
from __future__ import annotations

from typing import Callable

from .compare_images import compare_images
from .evidence import record_evidence
from .fetch_page import fetch_page
from .geocode import geocode_address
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
        "description": "Compare a listing image with a candidate image URL.",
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
        "description": "Read a permitted web page as text.",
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
            },
            "required": ["kind", "status", "claim", "source_urls", "strength"],
        },
    },
]

REGISTRY: dict[str, Callable[..., dict]] = {
    "reverse_image_search": reverse_image_search,
    "compare_images": compare_images,
    "geocode_address": geocode_address,
    "fetch_page": fetch_page,
    "record_evidence": record_evidence,
}
