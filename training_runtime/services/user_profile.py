from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROFILE_PATH = PROJECT_ROOT / "training_runtime" / "profile_settings.json"
ALLOWED_KINDS = {"cognitive", "mental", "physical"}


@dataclass
class UserProfileSettings:
    difficulty_level: int = 10
    excluded_kinds: list[str] = field(default_factory=list)
    excluded_domains: list[str] = field(default_factory=list)
    required_measurement_terms: list[str] = field(default_factory=list)
    reading_mode: str = "steps"
    language: str = "he"

    def to_dict(self) -> dict:
        return asdict(self)


def _clean_unique(values: list[str] | tuple[str, ...] | set[str] | None) -> list[str]:
    if not values:
        return []
    cleaned = {str(value).strip().lower() for value in values if str(value).strip()}
    return sorted(cleaned)


def normalize_profile(data: dict | None) -> UserProfileSettings:
    data = data or {}
    try:
        difficulty = int(data.get("difficulty_level", 10))
    except (TypeError, ValueError):
        difficulty = 10

    difficulty = max(1, min(10, difficulty))
    excluded_kinds = [kind for kind in _clean_unique(data.get("excluded_kinds")) if kind in ALLOWED_KINDS]
    excluded_domains = _clean_unique(data.get("excluded_domains"))
    required_measurement_terms = _clean_unique(data.get("required_measurement_terms"))

    return UserProfileSettings(
        difficulty_level=difficulty,
        excluded_kinds=excluded_kinds,
        excluded_domains=excluded_domains,
        required_measurement_terms=required_measurement_terms,
        reading_mode="smooth" if data.get("reading_mode") == "smooth" else "steps",
        language="en" if data.get("language") == "en" else "he",
    )


def load_profile_settings() -> UserProfileSettings:
    if not PROFILE_PATH.exists():
        return UserProfileSettings()

    try:
        data = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return UserProfileSettings()

    return normalize_profile(data)


def save_profile_settings(data: dict) -> UserProfileSettings:
    profile = normalize_profile(data)
    PROFILE_PATH.write_text(
        json.dumps(profile.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return profile
