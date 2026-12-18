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
# Two Lens searches can take 30–90 s each, so the wall clock is longer than 120 s.
WALL_CLOCK_S = int(os.getenv("STAYGUARD_WALL_CLOCK_S", "360"))
TOOL_TIMEOUT_S = 15
LENS_TIMEOUT_S = int(os.getenv("STAYGUARD_LENS_TIMEOUT_S", "180"))
FETCH_TIMEOUT_S = int(os.getenv("STAYGUARD_FETCH_TIMEOUT_S", "45"))
MAX_IMAGES = 2
MAX_UPLOAD_BYTES = 8 * 1024 * 1024

APIFY_LENS_ACTOR = os.getenv("APIFY_LENS_ACTOR", "thodor/google-lens-exact-matches")
APIFY_IMAGE_STORE = os.getenv("APIFY_IMAGE_STORE", "stayguard-images")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# Team contact belongs in .env as NOMINATIM_USER_AGENT; do not invent an email here.
USER_AGENT = os.getenv("NOMINATIM_USER_AGENT", "StayGuard-Hackathon/0.1")

CACHE_DIR = ROOT / "cache"
DATA_DIR = ROOT / "data"
TESTCASES_DIR = DATA_DIR / "testcases"
RUNS_DIR = ROOT / "runs"

# Pages we refuse to fetch. Users paste listing text instead.
BLOCKED_FETCH_HOSTS = (
    "booking.com",
    "airbnb.com",
    "airbnb.at",
    "airbnb.de",
)


def reload_env() -> None:
    """Re-read .env so the UI can switch live/replay without restarting Python."""
    # The sidebar writes STAYGUARD_MODE into the process. .env must not overwrite that choice.
    chosen_mode = os.environ.get("STAYGUARD_MODE")
    load_dotenv(ROOT / ".env", override=True)
    if chosen_mode in {"live", "replay"}:
        os.environ["STAYGUARD_MODE"] = chosen_mode
    global XAI_API_KEY, APIFY_TOKEN, OLOSTEP_API_KEY, MODEL, MODE, MAX_STEPS, WALL_CLOCK_S, LENS_TIMEOUT_S
    XAI_API_KEY = os.getenv("XAI_API_KEY", "")
    APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
    OLOSTEP_API_KEY = os.getenv("OLOSTEP_API_KEY", "")
    MODEL = os.getenv("STAYGUARD_MODEL", "grok-4.3")
    MODE = os.getenv("STAYGUARD_MODE", "live")
    MAX_STEPS = int(os.getenv("STAYGUARD_MAX_STEPS", "10"))
    WALL_CLOCK_S = int(os.getenv("STAYGUARD_WALL_CLOCK_S", "360"))
    LENS_TIMEOUT_S = int(os.getenv("STAYGUARD_LENS_TIMEOUT_S", "180"))


def current_mode() -> str:
    reload_env()
    mode = os.getenv("STAYGUARD_MODE", MODE or "live").strip().lower()
    return mode if mode in {"live", "replay"} else "live"


def replay() -> bool:
    return current_mode() == "replay"


def missing_keys() -> list[str]:
    reload_env()
    missing: list[str] = []
    if not XAI_API_KEY:
        missing.append("XAI_API_KEY")
    if not APIFY_TOKEN:
        missing.append("APIFY_TOKEN")
    if not OLOSTEP_API_KEY:
        missing.append("OLOSTEP_API_KEY")
    return missing
