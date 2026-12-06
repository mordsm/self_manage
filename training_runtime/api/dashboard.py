from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import requests
from google.auth.transport.requests import AuthorizedSession, Request
from google.oauth2.credentials import Credentials

GOOGLE_TOKEN_FILE = Path(os.getenv("SELF_MANAGE_GOOGLE_TOKEN_FILE", "C:/workspace/compass/data/google_token.json"))
TRELLO_CREDENTIALS_FILE = Path(
    os.getenv("SELF_MANAGE_TRELLO_CREDENTIALS_FILE", "C:/workspace/compass/data/trello_credentials.json")
)
MAIL_DATABASE_FILE = Path(os.getenv("SELF_MANAGE_MAIL_DATABASE_FILE", "C:/workspace/mail_manager/local.db"))
CACHE_SECONDS = max(30, int(os.getenv("SELF_MANAGE_DASHBOARD_CACHE_SECONDS", "300")))

_cache_lock = threading.Lock()
_cache: tuple[float, dict[str, Any]] | None = None


def _item(title: Any, meta: Any = "", *, due: Any = None, url: Any = None) -> dict[str, Any]:
    return {
        "title": str(title or "ללא כותרת"),
        "meta": str(meta or ""),
        "due": str(due or ""),
        "url": str(url or ""),
    }


def _google_session() -> AuthorizedSession:
    if not GOOGLE_TOKEN_FILE.is_file():
        raise FileNotFoundError("google token is missing")
    credentials = Credentials.from_authorized_user_file(str(GOOGLE_TOKEN_FILE))
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        GOOGLE_TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")
    return AuthorizedSession(credentials)


def _google_calendar() -> dict[str, Any]:
    now = datetime.now(UTC)
    response = _google_session().get(
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
        params={
            "timeMin": now.isoformat().replace("+00:00", "Z"),
            "timeMax": (now + timedelta(days=7)).isoformat().replace("+00:00", "Z"),
            "singleEvents": "true",
            "orderBy": "startTime",
            "maxResults": 10,
        },
        timeout=10,
    )
    response.raise_for_status()
    events = response.json().get("items", [])
    items = []
    for event in events:
        start = event.get("start") or {}
        items.append(
            _item(
                event.get("summary"),
                event.get("location"),
                due=start.get("dateTime") or start.get("date"),
                url=event.get("htmlLink"),
            )
        )
    return {"status": "ok", "items": items, "count": len(items)}


def _google_tasks() -> dict[str, Any]:
    session = _google_session()
    lists_response = session.get(
        "https://tasks.googleapis.com/tasks/v1/users/@me/lists",
        params={"maxResults": 20},
        timeout=10,
    )
    lists_response.raise_for_status()
    items: list[dict[str, Any]] = []
    for task_list in lists_response.json().get("items", []):
        if len(items) >= 12:
            break
        list_id = quote(str(task_list["id"]), safe="")
        response = session.get(
            f"https://tasks.googleapis.com/tasks/v1/lists/{list_id}/tasks",
            params={
                "showCompleted": "false",
                "showDeleted": "false",
                "showHidden": "false",
                "maxResults": max(1, 12 - len(items)),
            },
            timeout=10,
        )
        response.raise_for_status()
        for task in response.json().get("items", []):
            items.append(
                _item(
                    task.get("title"),
                    task_list.get("title"),
                    due=task.get("due"),
                    url=task.get("webViewLink"),
                )
            )
    return {"status": "ok", "items": items[:12], "count": len(items[:12])}


def _trello() -> dict[str, Any]:
    credentials = json.loads(TRELLO_CREDENTIALS_FILE.read_text(encoding="utf-8"))
    auth = {"key": credentials["api_key"], "token": credentials["token"]}
    boards_response = requests.get(
        "https://api.trello.com/1/members/me/boards",
        params={**auth, "filter": "open", "fields": "name,url"},
        timeout=10,
    )
    boards_response.raise_for_status()
    boards = {board["id"]: board.get("name", "Trello") for board in boards_response.json()}
    cards_response = requests.get(
        "https://api.trello.com/1/members/me/cards",
        params={
            **auth,
            "filter": "open",
            "fields": "name,due,dueComplete,url,idBoard",
            "limit": 20,
        },
        timeout=10,
    )
    cards_response.raise_for_status()
    cards = cards_response.json()
    items = [
        _item(
            card.get("name"),
            boards.get(card.get("idBoard"), "Trello"),
            due=card.get("due"),
            url=card.get("url"),
        )
        for card in cards
        if not card.get("dueComplete")
    ][:12]
    return {"status": "ok", "items": items, "count": len(items)}


def _mail() -> dict[str, Any]:
    if not MAIL_DATABASE_FILE.is_file():
        raise FileNotFoundError("mail database is missing")
    uri = f"file:{MAIL_DATABASE_FILE.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=3) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT from_name, from_email, subject, created_at
            FROM emails
            WHERE direction = 'incoming'
            ORDER BY created_at DESC
            LIMIT 12
            """
        ).fetchall()
    items = [
        _item(
            row["subject"] or "ללא נושא",
            row["from_name"] or row["from_email"] or "שולח לא ידוע",
            due=row["created_at"],
        )
        for row in rows
    ]
    return {"status": "ok", "items": items, "count": len(items)}


def _safe_source(loader: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    try:
        return loader()
    except Exception:
        return {"status": "unavailable", "items": [], "count": 0, "message": "לא זמין כרגע"}


def dashboard_data(*, force: bool = False) -> dict[str, Any]:
    global _cache
    now = time.monotonic()
    with _cache_lock:
        if not force and _cache and now - _cache[0] < CACHE_SECONDS:
            return _cache[1]

    loaders: dict[str, Callable[[], dict[str, Any]]] = {
        "trello": _trello,
        "mail": _mail,
        "calendar": _google_calendar,
        "tasks": _google_tasks,
    }
    with ThreadPoolExecutor(max_workers=4, thread_name_prefix="dashboard") as pool:
        futures = {name: pool.submit(_safe_source, loader) for name, loader in loaders.items()}
        sections = {name: future.result() for name, future in futures.items()}
    payload = {"generated_at": datetime.now(UTC).isoformat(), "sections": sections}
    with _cache_lock:
        _cache = (now, payload)
    return payload
