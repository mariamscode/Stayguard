"""Central settings, read from the environment at call time.

Do not snapshot STAYGUARD_MODE at import. Tests, the eval harness, and the UI
switch mode by setting the variable and calling get_settings().
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

TOOL_TIMEOUT_S = 15
APIFY_TIMEOUT_S = 90
MAX_IMAGES = 2
NOMINATIM_MIN_INTERVAL_S = 1.1

CACHE_DIR = ROOT / "cache"
DATA_DIR = ROOT / "data"
TESTCASES_DIR = DATA_DIR / "testcases"
RUNS_DIR = ROOT / "runs"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
APIFY_LENS_ACTOR_DEFAULT = "thodor/google-lens-exact-matches"

REPLAY_BANNER = (
    "Replay mode: tool results were loaded from cache and are marked cached."
)


@dataclass(frozen=True)
class Settings:
    xai_api_key: str
    apify_token: str
    olostep_api_key: str
    model: str
    mode: str
    max_steps: int
    wall_clock_s: int
    user_agent: str
    apify_lens_actor: str

    @property
    def replay(self) -> bool:
        return self.mode == "replay"


def get_settings(mode_override: str | None = None) -> Settings:
    """Read keys and mode now. mode_override wins over STAYGUARD_MODE."""
    load_dotenv(ROOT / ".env")
    mode = (mode_override or os.getenv("STAYGUARD_MODE", "live")).strip().lower()
    if mode not in {"live", "replay"}:
        mode = "live"
    return Settings(
        xai_api_key=os.getenv("XAI_API_KEY", ""),
        apify_token=os.getenv("APIFY_TOKEN", ""),
        olostep_api_key=os.getenv("OLOSTEP_API_KEY", ""),
        model=os.getenv("STAYGUARD_MODEL", "grok-4.3"),
        mode=mode,
        max_steps=int(os.getenv("STAYGUARD_MAX_STEPS", "10")),
        wall_clock_s=int(os.getenv("STAYGUARD_WALL_CLOCK_S", "120")),
        user_agent=os.getenv("NOMINATIM_USER_AGENT", "StayGuard-Hackathon/0.1"),
        apify_lens_actor=os.getenv("APIFY_LENS_ACTOR", APIFY_LENS_ACTOR_DEFAULT),
    )


def replay(mode_override: str | None = None) -> bool:
    return get_settings(mode_override).replay


def missing_keys() -> list[str]:
    settings = get_settings()
    missing: list[str] = []
    if not settings.xai_api_key:
        missing.append("XAI_API_KEY")
    if not settings.apify_token:
        missing.append("APIFY_TOKEN")
    if not settings.olostep_api_key:
        missing.append("OLOSTEP_API_KEY")
    return missing
