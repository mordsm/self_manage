from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any, Iterator

from fastapi import APIRouter
from pydantic import BaseModel, Field


router = APIRouter()

DB_PATH = Path(os.getenv("SELF_MANAGE_TRAINING_DB_PATH", "training_runtime/data/training_sessions.db"))


class TrainingSession(BaseModel):
    user_id: str = "moshe"
    session_date: date
    program_week: int | None = None
    session_type: str
    event_summary: str = ""
    trigger: str = ""
    automatic_interpretation: str = ""
    body_signals: list[str] = Field(default_factory=list)
    emotions: list[str] = Field(default_factory=list)
    action_urge: str = ""
    actual_response: str = ""
    working_hypothesis: str = ""
    chosen_value: str = ""
    alternative_response: str = ""
    practice_until_next_session: str = ""
    expected_obstacle: str = ""
    if_then_plan: str = ""
    key_insight: str = ""
    topics_to_revisit: list[str] = Field(default_factory=list)
    distress_before: int | None = Field(default=None, ge=0, le=10)
    distress_after: int | None = Field(default=None, ge=0, le=10)


class HistorySearch(BaseModel):
    user_id: str = "moshe"
    query: str = ""
    date_from: date | None = None
    date_to: date | None = None
    limit: int = Field(default=10, ge=1, le=50)


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    _init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def _init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS training_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                session_date TEXT NOT NULL,
                program_week INTEGER,
                session_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


@router.get("/training/context")
def load_training_context(user_id: str = "moshe") -> dict[str, Any]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT payload_json FROM training_sessions WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (user_id,),
        ).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) AS total FROM training_sessions WHERE user_id = ?",
            (user_id,),
        ).fetchone()["total"]

    recent = [json.loads(row["payload_json"]) for row in rows]
    return {
        "user_id": user_id,
        "program": {
            "cycle": 1,
            "week": 1,
            "session_number": int(total) + 1,
            "current_focus": "Notice the internal reaction before choosing the next action.",
        },
        "goals": [
            "more acceptance",
            "less reactivity",
            "listen before solving",
            "calm boundaries",
        ],
        "recent_sessions": recent,
        "recurring_patterns": _recurring_patterns(recent),
        "active_practice": {},
        "important_context": [],
        "safety_notes": [],
    }


@router.post("/training/sessions")
def save_training_session(session: TrainingSession) -> dict[str, Any]:
    payload = session.model_dump(mode="json")
    with _connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO training_sessions (user_id, session_date, program_week, session_type, payload_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session.user_id,
                session.session_date.isoformat(),
                session.program_week,
                session.session_type,
                json.dumps(payload, ensure_ascii=False),
            ),
        )
        conn.commit()
        session_id = str(cursor.lastrowid)
    return {"success": True, "session_id": session_id, "message": "Training session saved successfully"}


@router.post("/training/history/search")
def search_training_history(search: HistorySearch) -> dict[str, Any]:
    sql = "SELECT payload_json FROM training_sessions WHERE user_id = ?"
    params: list[object] = [search.user_id]
    if search.date_from:
        sql += " AND session_date >= ?"
        params.append(search.date_from.isoformat())
    if search.date_to:
        sql += " AND session_date <= ?"
        params.append(search.date_to.isoformat())
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(search.limit * 5)

    with _connection() as conn:
        rows = conn.execute(sql, params).fetchall()

    query = search.query.lower().strip()
    results = []
    for row in rows:
        item = json.loads(row["payload_json"])
        if not query or query in json.dumps(item, ensure_ascii=False).lower():
            results.append(item)
        if len(results) >= search.limit:
            break
    return {"results": results}


@router.get("/training/progress")
def get_progress_review(user_id: str = "moshe", period: str = "last_30_days") -> dict[str, Any]:
    with _connection() as conn:
        rows = conn.execute(
            "SELECT payload_json FROM training_sessions WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()

    sessions = [json.loads(row["payload_json"]) for row in rows]
    return {
        "period": period,
        "sessions_completed": len(sessions),
        "dominant_patterns": _dominant_values(sessions, "trigger"),
        "observed_improvements": _observed_improvements(sessions),
        "persistent_difficulties": _dominant_values(sessions, "action_urge"),
        "practices_that_helped": _dominant_values(sessions, "practice_until_next_session"),
        "suggested_next_focus": "Keep noticing the space between internal tension and response.",
    }


def _dominant_values(sessions: list[dict[str, Any]], field: str) -> list[str]:
    counts: dict[str, int] = {}
    for session in sessions:
        value = str(session.get(field) or "").strip()
        if value:
            counts[value] = counts.get(value, 0) + 1
    return [value for value, _count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:3]]


def _observed_improvements(sessions: list[dict[str, Any]]) -> list[str]:
    improvements = []
    for session in sessions:
        before = session.get("distress_before")
        after = session.get("distress_after")
        if before is not None and after is not None and int(after) < int(before):
            improvements.append(f"Distress moved from {before} to {after}.")
    return improvements[:5]


def _recurring_patterns(recent: list[dict[str, Any]]) -> list[str]:
    patterns = _dominant_values(recent, "trigger")
    return [f"Recurring trigger: {pattern}" for pattern in patterns]
