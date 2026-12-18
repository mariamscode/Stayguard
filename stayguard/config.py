"""Central settings, read from .env. Never hard-code keys anywhere else."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

XAI_API_KEY = os.getenv("XAI_API_KEY", "")
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
OLOSTEP_API_KEY = os.getenv("OLOSTEP_API_KEY", "")

MODEL = os.getenv("STAYGUARD_MODEL", "grok-4.3")  # demo: grok-4.7
MODE = os.getenv("STAYGUARD_MODE", "live")  # live | replay
MAX_STEPS = int(os.getenv("STAYGUARD_MAX_STEPS", "10"))
WALL_CLOCK_S = int(os.getenv("STAYGUARD_WALL_CLOCK_S", "120"))
TOOL_TIMEOUT_S = 15
MAX_IMAGES = 2

APIFY_LENS_ACTOR = os.getenv("APIFY_LENS_ACTOR", "thodor/google-lens-exact-matches")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# Team contact belongs in .env as NOMINATIM_USER_AGENT; do not invent an email here.
USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "StayGuard-Hackathon/0.1")

CACHE_DIR = ROOT / "cache"
DATA_DIR = ROOT / "data"
TESTCASES_DIR = DATA_DIR / "testcases"
RUNS_DIR = ROOT / "runs"


def replay() -> bool:
    return MODE == "replay"


def missing_keys() -> list[str]:
    missing: list[str] = []
    if not XAI_API_KEY:
        missing.append("XAI_API_KEY")
    if not APIFY_TOKEN:
        missing.append("APIFY_TOKEN")
    if not OLOSTEP_API_KEY:
        missing.append("OLOSTEP_API_KEY")
    return missing
