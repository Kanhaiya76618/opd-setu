"""Settings from the environment (ARCHITECTURE section 8). Every variable is optional.

Read once via `get_settings()`. Tests that change the environment call
`get_settings.cache_clear()` (and `providers.registry.get_registry.cache_clear()`).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict

VERSION = "0.1.0"

APP_DIR = Path(__file__).resolve().parent  # backend/app
BACKEND_DIR = APP_DIR.parent  # backend
ROOT_DIR = BACKEND_DIR.parent  # repo root locally, /app in the container

LLM_PROVIDER_CHOICES = ("auto", "gemini", "openai", "sarvam", "rules")

# Every LLM call has this timeout and a rules fallback (ARCHITECTURE section 3).
LLM_TIMEOUT_S = 4.0

# Values copied unedited from .env.example must not count as real keys.
_PLACEHOLDER_PREFIXES = ("your-", "your_", "<", "changeme", "replace", "xxx", "sk-xxx")


def clean_key(value: str | None) -> str:
    """Return the key, or "" when it is missing, blank or an obvious placeholder."""
    if value is None:
        return ""
    value = value.strip().strip('"').strip("'").strip()
    if not value or value.lower().startswith(_PLACEHOLDER_PREFIXES):
        return ""
    return value


def parse_doctor_pins(raw: str) -> dict[str, str]:
    """"dr-meena:1234, dr-ravi:9999" -> {"dr-meena": "1234", "dr-ravi": "9999"} (bad pairs skipped)."""
    pins: dict[str, str] = {}
    for pair in raw.split(","):
        doctor_id, sep, pin = pair.partition(":")
        doctor_id, pin = doctor_id.strip(), pin.strip()
        if sep and doctor_id and clean_key(pin):
            pins[doctor_id] = pin
    return pins


class Settings(BaseModel):
    """Runtime configuration. Construct with `Settings.from_env()`."""

    model_config = ConfigDict(frozen=True)

    sarvam_api_key: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    llm_provider: str = "auto"
    data_dir: Path = Path("/data")
    port: int = 8000
    # Desk PIN: DESK_PIN, else the older STAFF_PIN, else "2468" (the demo works with no .env).
    desk_pin: str = "2468"
    # DOCTOR_PINS "dr-meena:1234,dr-ravi:9999" overrides the seeded demo doctors' PINs.
    doctor_pins: dict[str, str] = {}
    # EMERGENCY_COUNTERS: emergency counters 1..N (default 3).
    emergency_counters: int = 3
    version: str = VERSION
    llm_timeout_s: float = LLM_TIMEOUT_S
    # Not env-configurable: fixed locations inside the image (and the repo for local dev).
    frontend_dist: Path = ROOT_DIR / "frontend" / "dist"
    piper_voices_dir: Path = ROOT_DIR / "voices"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if env is None else env

        llm_provider = (env.get("LLM_PROVIDER") or "auto").strip().lower()
        if llm_provider not in LLM_PROVIDER_CHOICES:
            llm_provider = "auto"

        try:
            port = int((env.get("PORT") or "8000").strip())
        except ValueError:
            port = 8000

        data_dir = (env.get("DATA_DIR") or "").strip() or "/data"

        try:
            counters = int((env.get("EMERGENCY_COUNTERS") or "3").strip())
        except ValueError:
            counters = 3
        counters = max(1, min(counters, 50))

        return cls(
            sarvam_api_key=clean_key(env.get("SARVAM_API_KEY")),
            gemini_api_key=clean_key(env.get("GEMINI_API_KEY")),
            openai_api_key=clean_key(env.get("OPENAI_API_KEY")),
            llm_provider=llm_provider,
            data_dir=Path(data_dir),
            port=port,
            desk_pin=(env.get("DESK_PIN") or "").strip() or (env.get("STAFF_PIN") or "").strip() or "2468",
            doctor_pins=parse_doctor_pins(env.get("DOCTOR_PINS") or ""),
            emergency_counters=counters,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
