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
        "description": (
            "Save one finding. kind must be one of: image_reuse, address_check, "
            "name_cross_check, official_site_match, price_plausibility, payment_request, "
            "review_pattern, social_mentions, contradiction, other. "
            "status must be VERIFIED, RISK_INDICATOR, MISSING or INCONCLUSIVE. "
            "Every source_url must already have been returned by a tool in this run."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": [
                        "image_reuse",
                        "address_check",
                        "name_cross_check",
                        "official_site_match",
                        "price_plausibility",
                        "payment_request",
                        "review_pattern",
                        "social_mentions",
                        "contradiction",
                        "other",
                    ],
                },
                "status": {
                    "type": "string",
                    "enum": ["VERIFIED", "RISK_INDICATOR", "MISSING", "INCONCLUSIVE"],
                },
                "claim": {"type": "string"},
                "source_urls": {"type": "array", "items": {"type": "string"}},
                "strength": {"type": "string", "enum": ["weak", "moderate", "strong"]},
                "match_context": {
                    "type": "string",
                    "enum": [
                        "SAME_PROPERTY",
                        "DIFFERENT_PROPERTY",
                        "STOCK_OR_GENERIC",
                        "UNCLEAR",
                        "NOT_APPLICABLE",
                    ],
                },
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
