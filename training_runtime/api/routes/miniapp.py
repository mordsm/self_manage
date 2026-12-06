from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import parse_qsl

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from training_runtime.api.dashboard import dashboard_data

router = APIRouter(prefix="/api/miniapp", tags=["telegram-mini-app"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DAILY_FILE = Path(
    os.getenv(
        "SELF_MANAGE_DAILY_EXERCISES_FILE",
        str(PROJECT_ROOT / "data" / "daily_exercises.json"),
    )
)
PROGRESS_DB = Path(
    os.getenv(
        "SELF_MANAGE_MINIAPP_DB_PATH",
        str(PROJECT_ROOT / "training_runtime" / "data" / "miniapp_progress.db"),
    )
)
STATIC_IMG_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"
TTS_CACHE_DIR = PROJECT_ROOT / "training_runtime" / "data" / "tts_cache"
TTS_VOICE = os.getenv("SELF_MANAGE_TTS_VOICE", "he-IL-HilaNeural")
TTS_MEDIA_TYPE = "audio/mpeg"
MAX_INIT_DATA_AGE_SECONDS = 24 * 60 * 60


class BootstrapRequest(BaseModel):
    init_data: str = ""
    dev_user_id: str | None = None


class DashboardRequest(BootstrapRequest):
    force: bool = False


class ProgressEventRequest(BaseModel):
    init_data: str = ""
    dev_user_id: str | None = None
    workout_date: str
    exercise_id: str
    event_type: str = Field(pattern=r"^[a-z_]{2,40}$")
    elapsed_seconds: int = Field(default=0, ge=0, le=24 * 60 * 60)
    result: dict[str, Any] = Field(default_factory=dict)


class TtsRequest(BaseModel):
    init_data: str = ""
    dev_user_id: str | None = None
    text: str = Field(min_length=1, max_length=1500)


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    PROGRESS_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(PROGRESS_DB)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS miniapp_users (
                telegram_user_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                first_seen_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS miniapp_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_user_id TEXT NOT NULL,
                workout_date TEXT NOT NULL,
                exercise_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                elapsed_seconds INTEGER NOT NULL DEFAULT 0,
                result_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY(telegram_user_id) REFERENCES miniapp_users(telegram_user_id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS ix_miniapp_progress_user_date "
            "ON miniapp_progress(telegram_user_id, workout_date)"
        )
        conn.commit()
        yield conn
    finally:
        conn.close()


def _telegram_user(init_data: str) -> dict[str, Any]:
    bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    if not bot_token:
        raise HTTPException(status_code=503, detail="telegram_bot_token_not_configured")
    if not init_data:
        raise HTTPException(status_code=401, detail="telegram_init_data_required")

    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", "")
    if not received_hash:
        raise HTTPException(status_code=401, detail="telegram_hash_missing")

    data_check_string = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(received_hash, expected_hash):
        raise HTTPException(status_code=401, detail="telegram_init_data_invalid")

    try:
        auth_date = int(values.get("auth_date", "0"))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="telegram_auth_date_invalid") from exc
    if auth_date <= 0 or abs(int(time.time()) - auth_date) > MAX_INIT_DATA_AGE_SECONDS:
        raise HTTPException(status_code=401, detail="telegram_init_data_expired")

    try:
        user = json.loads(values.get("user", "{}"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=401, detail="telegram_user_invalid") from exc
    if not user.get("id"):
        raise HTTPException(status_code=401, detail="telegram_user_missing")
    return user


def _authenticated_user(init_data: str, dev_user_id: str | None) -> dict[str, Any]:
    if init_data:
        return _telegram_user(init_data)
    dev_mode = (os.getenv("SELF_MANAGE_MINIAPP_DEV_MODE") or "").lower() in {"1", "true", "yes"}
    if dev_mode and dev_user_id:
        return {"id": f"dev:{dev_user_id}", "first_name": "משתמש בדיקה"}
    raise HTTPException(status_code=401, detail="open_from_telegram")


def _display_name(user: dict[str, Any]) -> str:
    full = " ".join(
        part.strip() for part in (str(user.get("first_name") or ""), str(user.get("last_name") or "")) if part.strip()
    )
    return full or str(user.get("username") or user.get("id"))


def _remember_user(user: dict[str, Any]) -> None:
    now = datetime.now(timezone.utc).isoformat()
    user_id = str(user["id"])
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO miniapp_users (telegram_user_id, display_name, first_seen_at, last_seen_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_user_id) DO UPDATE SET
                display_name = excluded.display_name,
                last_seen_at = excluded.last_seen_at
            """,
            (user_id, _display_name(user), now, now),
        )
        conn.commit()


def _interaction_kind(exercise: dict[str, Any]) -> str:
    explicit = str(exercise.get("interaction_kind") or exercise.get("subtype") or "").lower()
    if explicit:
        return explicit
    category = str(exercise.get("category") or exercise.get("type") or "").lower()
    identity = " ".join(str(exercise.get(key) or "") for key in ("slug", "title")).lower()
    if category == "physical":
        return "movement"
    if any(term in identity for term in ("breath", "נשימ", "שאיפה", "נשיפה")):
        return "breathing"
    text = " ".join(
        str(exercise.get(key) or "") for key in ("title", "speech_text", "display_text", "instructions")
    ).lower()
    if any(term in text for term in ("memory", "זיכר", "זכור", "recall")):
        return "memory"
    return "guided"


def _visual_for_slug(raw_slug: Any) -> str | None:
    slug = re.sub(r"[^a-z0-9]+", "_", str(raw_slug or "").lower()).strip("_")
    if not slug:
        return None
    aliases = {
        "summarize_150": "summarize_150_words",
        "distraction_control": "distraction_control_drill",
        "coordination_pattern": "opposite_hand_leg_move",
    }
    names = [slug, aliases.get(slug, "")]
    for name in names:
        if not name:
            continue
        for prefix in ("", "on_demand_"):
            for extension in (".png", ".jpg", ".jpeg", ".webp"):
                candidate = STATIC_IMG_DIR / f"{prefix}{name}{extension}"
                if candidate.is_file():
                    return f"/static/img/{candidate.name}"
    return None


def _media(exercise: dict[str, Any]) -> list[dict[str, str]]:
    items = exercise.get("media") if isinstance(exercise.get("media"), list) else []
    normalized: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        normalized.append(
            {
                "type": str(item.get("type") or item.get("media_type") or "image"),
                "url": str(item["url"]),
                "title": str(item.get("title") or ""),
            }
        )
    visual = str(exercise.get("visual_asset") or "").strip()
    if visual and not normalized:
        if not visual.startswith(("http://", "https://", "/")):
            visual = f"/static/img/{visual}"
        normalized.append({"type": "image", "url": visual, "title": str(exercise.get("title") or "")})
    if not normalized:
        fallback = _visual_for_slug(exercise.get("slug"))
        if fallback:
            normalized.append({"type": "image", "url": fallback, "title": str(exercise.get("title") or "")})
    return normalized


_DURATION_RE = re.compile(
    r"(\d+)(?:\s*[–-]\s*(\d+))?\s*(שניות|שנייה|שניה|דקות|דקה|seconds?|secs?|sec\b|minutes?|mins?|min\b)",
    re.IGNORECASE,
)
_REPEAT_RE = re.compile(
    r"(?:חזור|חזרו)(?![א-ת])\D{0,24}(\d+)(?:\s*[–-]\s*(\d+))?\s*פעמים"
    r"|repeat\D{0,24}(\d+)(?:\s*[–-]\s*(\d+))?\s*times?",
    re.IGNORECASE,
)
_NON_ACTION_PREFIXES = ("מינון", "התקדמות", "תדירות", "יעד")


def _duration_segments(text: str) -> list[int]:
    durations: list[int] = []
    for match in _DURATION_RE.finditer(text):
        value = int(match.group(1))
        unit = match.group(3).lower()
        durations.append(value * 60 if unit.startswith(("דק", "min")) else value)
    return durations


def _steps(exercise: dict[str, Any]) -> list[dict[str, Any]]:
    raw = exercise.get("how_to")
    if not isinstance(raw, list) or not raw:
        text = str(exercise.get("display_text") or exercise.get("speech_text") or exercise.get("instructions") or "")
        raw = [line.strip() for line in text.splitlines() if line.strip()] or [text]
    raw = [str(line).strip() for line in raw if str(line).strip()]
    declared_duration = max(1, int(exercise.get("duration_seconds") or int(exercise.get("minutes") or 1) * 60))
    media = _media(exercise)

    # A top-level timer defines the whole envelope; shorter values in later
    # instructions are event-driven cues rather than scheduled phases.
    for line in raw:
        values = _duration_segments(line)
        if values and any(term in line.lower() for term in ("timer", "טיימר")) and values[0] >= declared_duration:
            return [{
                "id": "step_1",
                "at_seconds": 0,
                "duration_seconds": declared_duration,
                "instruction": " ".join(raw),
                "media_index": 0,
            }]

    groups: list[list[dict[str, Any]]] = []
    pending_text: list[str] = []
    trailing_text: list[str] = []
    repeated = False

    for line in raw:
        if line.lstrip().startswith(_NON_ACTION_PREFIXES):
            continue
        repeat_match = _REPEAT_RE.search(line)
        if repeat_match and groups:
            count = max(1, int(repeat_match.group(1) or repeat_match.group(3)))
            block_size = 1 if len(groups[-1]) > 1 else min(2, len(groups))
            block = groups[-block_size:]
            for group in block:
                for segment in group:
                    segment["instruction"] = f"סבב 1 מתוך {count}: {segment['instruction']}"
            for round_number in range(2, count + 1):
                for group in block:
                    groups.append([
                        {
                            **segment,
                            "instruction": re.sub(
                                r"^סבב 1 מתוך \d+: ",
                                f"סבב {round_number} מתוך {count}: ",
                                segment["instruction"],
                            ),
                        }
                        for segment in group
                    ])
            repeated = True
            continue

        durations = _duration_segments(line)
        if not durations:
            if groups:
                trailing_text.append(line)
            else:
                pending_text.append(line)
            continue

        prefix = " ".join(pending_text)
        pending_text.clear()
        each_side = any(term in line.lower() for term in ("כל צד", "בכל צד", "each side"))
        group: list[dict[str, Any]] = []
        if each_side and len(durations) == 1:
            for side in ("צד ראשון", "צד שני"):
                instruction = f"{prefix} {line} — {side}".strip()
                group.append({"duration_seconds": durations[0], "instruction": instruction})
        else:
            for part_index, seconds in enumerate(durations):
                suffix = f" — מקטע {part_index + 1} מתוך {len(durations)}" if len(durations) > 1 else ""
                instruction = f"{prefix} {line}{suffix}".strip()
                group.append({"duration_seconds": seconds, "instruction": instruction})
        groups.append(group)

    if not groups:
        segment = max(1, declared_duration // max(1, len(raw)))
        elapsed = 0
        timeline = []
        for index, text in enumerate(raw):
            seconds = declared_duration - elapsed if index == len(raw) - 1 else segment
            timeline.append({
                "id": f"step_{index + 1}",
                "at_seconds": elapsed,
                "duration_seconds": seconds,
                "instruction": text,
                "media_index": min(index, max(0, len(media) - 1)),
            })
            elapsed += seconds
        return timeline

    if trailing_text:
        suffix = " ".join(trailing_text)
        targets = [segment for group in groups for segment in group]
        if repeated:
            for segment in targets:
                if "מקטע 1" in segment["instruction"] or len(targets) == 1:
                    segment["instruction"] += f" {suffix}"
        else:
            targets[-1]["instruction"] += f" {suffix}"

    timeline: list[dict[str, Any]] = []
    elapsed = 0
    for index, segment in enumerate(segment for group in groups for segment in group):
        timeline.append({
            "id": f"step_{index + 1}",
            "at_seconds": elapsed,
            "duration_seconds": segment["duration_seconds"],
            "instruction": segment["instruction"],
            "media_index": min(index, max(0, len(media) - 1)),
        })
        elapsed += segment["duration_seconds"]
    return timeline


def _database_daily_payload() -> dict[str, Any] | None:
    source_mode = (os.getenv("SELF_MANAGE_MINIAPP_SOURCE") or "auto").lower()
    if source_mode == "json":
        return None
    try:
        from training_runtime.api.routes.today import get_today

        plan = get_today()
        data = plan.model_dump(mode="json") if hasattr(plan, "model_dump") else dict(plan)
        items = data.get("items") or []
        if not items:
            return None
        exercises = []
        for item in items:
            ex = item.get("exercise") or {}
            how_to = ex.get("how_to") if isinstance(ex.get("how_to"), list) else []
            notes = str(ex.get("notes") or "").strip()
            display_lines = ([notes] if notes else []) + [str(step) for step in how_to if str(step).strip()]
            exercises.append(
                {
                    "id": ex.get("id"),
                    "slug": ex.get("slug"),
                    "plan_item_id": item.get("plan_item_id"),
                    "category": item.get("kind"),
                    "title": ex.get("label") or ex.get("slug"),
                    "speech_text": " ".join(display_lines),
                    "display_text": "\n".join(display_lines),
                    "how_to": how_to,
                    "media": ex.get("media") or [],
                    "minutes": ex.get("minutes_default") or 1,
                    "difficulty": "adaptive",
                    "safety": notes if item.get("kind") == "physical" else "",
                }
            )
        return {
            "date": data.get("plan_date") or date.today().isoformat(),
            "workout_name": "האימון היומי",
            "source": "self_manage_database_plan",
            "exercises": exercises,
        }
    except Exception:
        if source_mode == "database":
            raise HTTPException(status_code=503, detail="daily_database_plan_unavailable")
        return None


def _workout() -> dict[str, Any]:
    payload = _database_daily_payload()
    if payload is None:
        if not DAILY_FILE.exists():
            raise HTTPException(status_code=503, detail="daily_workout_not_ready")
        try:
            payload = json.loads(DAILY_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=500, detail="daily_workout_invalid") from exc

    exercises = []
    for position, source in enumerate(payload.get("exercises") or []):
        if not isinstance(source, dict):
            continue
        declared_duration = max(1, int(source.get("duration_seconds") or int(source.get("minutes") or 1) * 60))
        timeline = _steps({**source, "duration_seconds": declared_duration})
        timeline_duration = sum(max(0, int(step.get("duration_seconds") or 0)) for step in timeline)
        duration = timeline_duration or declared_duration
        exercises.append(
            {
                "id": str(source.get("plan_item_id") or source.get("id") or f"exercise_{position + 1}"),
                "source_exercise_id": source.get("id"),
                "position": position,
                "type": str(source.get("category") or source.get("type") or "general"),
                "title": str(source.get("title") or "תרגיל"),
                "instructions": str(source.get("display_text") or source.get("speech_text") or ""),
                "duration_seconds": duration,
                "difficulty": source.get("difficulty") or "adaptive",
                "interaction_kind": _interaction_kind(source),
                "media": _media(source),
                "timeline": timeline,
                "safety": source.get("safety") or (
                    "עצור אם מופיעים כאב, סחרחורת או קוצר נשימה חריג."
                    if str(source.get("category") or "").lower() == "physical"
                    else ""
                ),
            }
        )
    return {
        "date": str(payload.get("date") or date.today().isoformat()),
        "workout_name": str(payload.get("workout_name") or "האימון היומי"),
        "language": "he",
        "source": str(payload.get("source") or "self_manage"),
        "exercises": exercises,
    }


def _progress(user_id: str, workout_date: str) -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            """
            SELECT exercise_id, event_type, elapsed_seconds, result_json, created_at
            FROM miniapp_progress
            WHERE telegram_user_id = ? AND workout_date = ?
            ORDER BY id
            """,
            (user_id, workout_date),
        ).fetchall()
    return [
        {
            "exercise_id": row["exercise_id"],
            "event_type": row["event_type"],
            "elapsed_seconds": row["elapsed_seconds"],
            "result": json.loads(row["result_json"] or "{}"),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


@router.get("/capabilities")
def capabilities() -> dict[str, Any]:
    return {
        "telegram_auth": bool((os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()),
        "dev_mode": (os.getenv("SELF_MANAGE_MINIAPP_DEV_MODE") or "").lower() in {"1", "true", "yes"},
        "speech_synthesis": "edge_neural_with_browser_fallback",
        "speech_voice": TTS_VOICE,
        "speech_recognition": "browser_optional",
        "ai_required": False,
    }


@router.post("/bootstrap")
def bootstrap(request: BootstrapRequest) -> dict[str, Any]:
    user = _authenticated_user(request.init_data, request.dev_user_id)
    _remember_user(user)
    workout = _workout()
    user_id = str(user["id"])
    return {
        "user": {"id": user_id, "display_name": _display_name(user)},
        "workout": workout,
        "progress": _progress(user_id, workout["date"]),
    }


def _dashboard_user_allowed(user: dict[str, Any]) -> bool:
    configured = os.getenv("SELF_MANAGE_DASHBOARD_TELEGRAM_IDS", "")
    allowed = {value.strip() for value in configured.split(",") if value.strip()}
    if str(user.get("id")) in allowed:
        return True
    return str(user.get("id", "")).startswith("dev-") and (
        os.getenv("SELF_MANAGE_MINIAPP_DEV_MODE") or ""
    ).lower() in {"1", "true", "yes"}


@router.post("/dashboard")
async def dashboard(request: DashboardRequest) -> dict[str, Any]:
    user = _authenticated_user(request.init_data, request.dev_user_id)
    if not _dashboard_user_allowed(user):
        raise HTTPException(status_code=403, detail="dashboard_not_authorized")
    return await asyncio.to_thread(dashboard_data, force=request.force)


@router.post("/progress")
def save_progress(request: ProgressEventRequest) -> dict[str, Any]:
    user = _authenticated_user(request.init_data, request.dev_user_id)
    _remember_user(user)
    now = datetime.now(timezone.utc).isoformat()
    with _connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO miniapp_progress (
                telegram_user_id, workout_date, exercise_id, event_type,
                elapsed_seconds, result_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(user["id"]),
                request.workout_date,
                request.exercise_id,
                request.event_type,
                request.elapsed_seconds,
                json.dumps(request.result, ensure_ascii=False),
                now,
            ),
        )
        conn.commit()
    return {"ok": True, "event_id": cursor.lastrowid}


@router.post("/tts", response_class=FileResponse)
async def natural_tts(request: TtsRequest) -> FileResponse:
    _authenticated_user(request.init_data, request.dev_user_id)
    text = " ".join(request.text.split())
    if not text:
        raise HTTPException(status_code=422, detail="tts_text_required")
    digest = hashlib.sha256(f"{TTS_VOICE}\n{text}".encode("utf-8")).hexdigest()
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    target = TTS_CACHE_DIR / f"{digest}.mp3"
    if not target.exists():
        try:
            import edge_tts

            temporary = target.with_suffix(".tmp.mp3")
            await edge_tts.Communicate(text=text, voice=TTS_VOICE, rate="-5%").save(str(temporary))
            temporary.replace(target)
        except Exception as exc:
            raise HTTPException(status_code=503, detail="natural_voice_unavailable") from exc
    return FileResponse(target, media_type=TTS_MEDIA_TYPE, filename="guidance.mp3")
