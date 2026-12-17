"""Opt-in, local-only coach fallback. No network, no automatic exercise completion."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

HOME = Path(os.environ.get("SELF_MANAGE_COACH_HOME", str(Path.home() / ".self_manage" / "coach")))
DEFAULT = {
    "enabled": False,
    "locale": "en",
    "checkpoints": [
        {"at": "08:00", "kind": "morning"},
        {"at": "12:00", "kind": "checkin"},
        {"at": "18:00", "kind": "reflection"},
    ],
    "quiet_windows": [],
    "vehicle_windows": [],
    "weekly_base": {},
    "adventures": [],
    "max_late_minutes": 45,
    "retry_minutes": 15,
    "profile": {},
}
PROMPTS = {
    "en": {
        "morning": "What is the one useful action to begin today? Keep the base routine and make room for discovery.",
        "checkin": "What actually happened? What blocked you? What will you commit to before the next check-in?",
        "reflection": "What did you discover? What was too easy or boring? What will you change next time?",
        "weekly": "What patterns do you see? Choose one small experiment for next week and define how to evaluate it.",
        "commitment": "You chose this commitment. Is it done, partial, or still pending? If postponing, agree on another time today.",
    },
    "he": {
        "morning": "מה הפעולה האחת שכדאי להתחיל בה? שמור על אימון הבסיס ועל מרחב לגילוי.",
        "checkin": "מה קרה בפועל? מה חסם אותך? למה תתחייב עד הבדיקה הבאה?",
        "reflection": "מה גילית? מה היה קל מדי או משעמם? מה נשנה בפעם הבאה?",
        "weekly": "איזה דפוס זיהית? בחר ניסוי קטן לשבוע הבא והגדר איך תבדוק אותו.",
        "commitment": "בחרת בהתחייבות הזאת. מה מצב הביצוע? אם דוחים, קבע זמן אחר היום.",
    },
}
STATUSES = {"done", "partial", "not_done", "unknown", "deferred", "critical", "substituted", "reflected"}

def local_now() -> datetime:
    return datetime.now().astimezone()

def hhmm(value: str) -> int:
    if len(value) != 5 or value[2] != ":" or not (value[:2]+value[3:]).isdigit():
        raise ValueError("Time must be HH:MM")
    h, m = map(int, value.split(":"))
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError("Time must be HH:MM")
    return 60*h+m

def in_window(now: datetime, window: dict[str, Any]) -> bool:
    # Day indexes use Python weekday: Monday=0, Sunday=6.
    minute = now.hour*60+now.minute
    start, end = hhmm(window["from"]), 1440 if window["to"] == "24:00" else hhmm(window["to"])
    if start >= end:
        raise ValueError("Windows must be same-day; split overnight windows")
    return now.weekday() in window["days"] and start <= minute < end

def quiet(now: datetime, cfg: dict) -> bool:
    return any(in_window(now, w) for w in cfg["quiet_windows"])

def validate_config(cfg: dict) -> dict:
    result = {**DEFAULT, **cfg}
    if result["locale"] not in PROMPTS:
        raise ValueError("Unsupported locale")
    if not isinstance(result["enabled"], bool):
        raise ValueError("enabled must be boolean")
    for window in result["quiet_windows"] + result["vehicle_windows"]:
        if hhmm(window["from"]) >= (1440 if window["to"] == "24:00" else hhmm(window["to"])) or any(d not in range(7) for d in window["days"]):
            raise ValueError("Invalid same-day window")
    seen = set()
    for slot in result["checkpoints"]:
        hhmm(slot["at"])
        if slot["kind"] not in {"morning", "checkin", "reflection", "weekly"}:
            raise ValueError("Invalid checkpoint kind")
        if any(d not in range(7) for d in slot.get("days", list(range(7)))):
            raise ValueError("Invalid checkpoint weekday")
        # Reject ambiguous overlapping slots. One coaching invitation at a time.
        for day in slot.get("days", list(range(7))):
            key = (day, slot["at"])
            if key in seen:
                raise ValueError("Duplicate checkpoint")
            seen.add(key)
    for key in ("max_late_minutes", "retry_minutes"):
        if not isinstance(result[key], int) or not 1 <= result[key] <= 180:
            raise ValueError(f"Invalid {key}")
    return result

def load_config(home: Path) -> dict:
    path = home / "config.json"
    if not path.exists():
        return validate_config({})
    with path.open(encoding="utf-8") as f:
        return validate_config(json.load(f))

def init_config(home: Path) -> Path:
    home.mkdir(parents=True, exist_ok=True)
    path = home / "config.json"
    if not path.exists():
        # Exclusive creation: never replace private preferences.
        with path.open("x", encoding="utf-8") as f:
            json.dump(DEFAULT, f, indent=2, ensure_ascii=False)
    return path

def connect(home: Path) -> sqlite3.Connection:
    home.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(home / "journal.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS coach_events (
      event_id TEXT PRIMARY KEY, kind TEXT NOT NULL, due_at TEXT NOT NULL,
      payload TEXT NOT NULL, last_shown TEXT, lease_until TEXT, status TEXT NOT NULL DEFAULT 'pending',
      result TEXT, updated_at TEXT
    )""")
    return db

def at_time(now: datetime, value: str) -> datetime:
    minutes = hhmm(value)
    return now.replace(hour=minutes//60, minute=minutes%60, second=0, microsecond=0)

def eligible_adventure(cfg: dict, now: datetime, db: sqlite3.Connection) -> dict | None:
    """Select only locally supplied activities; never invent an unsafe exercise."""
    has_car = any(in_window(now, w) for w in cfg["vehicle_windows"])
    prior = [json.loads(r[0]).get("adventure", {}).get("id") for r in db.execute(
        "SELECT payload FROM coach_events WHERE kind='morning' ORDER BY due_at DESC LIMIT 10"
    ) if json.loads(r[0]).get("adventure")]
    prior = [x for x in prior if x]
    candidates = [a for a in cfg["adventures"] if a.get("id") and a.get("title") and a.get("approved") is True
                  and (not a.get("requires_vehicle") or has_car)
                  and (not a.get("outdoor") or a.get("conditions_confirmed_date") == now.date().isoformat())]
    candidates.sort(key=lambda a: (a["id"] in prior, a["id"]))
    return candidates[0] if candidates else None

def enqueue_due(db: sqlite3.Connection, cfg: dict, now: datetime) -> None:
    if not cfg["enabled"] or quiet(now, cfg):
        return
    # Only enqueue current-day checkpoints that are still timely. Missed ones
    # are not stacked after sleep, restart, or a quiet window.
    slots = sorted(cfg["checkpoints"], key=lambda s: hhmm(s["at"]), reverse=True)
    for slot in slots:
        if now.weekday() not in slot.get("days", list(range(7))):
            continue
        due = at_time(now, slot["at"])
        age = (now-due).total_seconds()/60
        if not 0 <= age <= cfg["max_late_minutes"] or quiet(due, cfg):
            continue
        event_id = f"slot:{now.date()}:{slot['at']}:{slot['kind']}"
        payload = {"prompt": PROMPTS[cfg["locale"]][slot["kind"]]}
        if slot["kind"] == "morning":
            payload["base"] = cfg["weekly_base"].get(str(now.weekday()), "")
            payload["adventure"] = eligible_adventure(cfg, now, db)
            last = db.execute("SELECT result FROM coach_events WHERE result IS NOT NULL ORDER BY updated_at DESC LIMIT 1").fetchone()
            if last:
                scores = json.loads(last[0]).get("ratings", {})
                if scores.get("complexity", 5) <= 2 or scores.get("interest", 5) <= 2:
                    payload["hint"] = ("בחר מיומנות חדשה מרשימה מאושרת, לא עוד חזרות. בדוק התאמה ובטיחות." if cfg["locale"] == "he" else "Try a new approved skill rather than more repetitions; check suitability and safety.")
        db.execute("INSERT OR IGNORE INTO coach_events(event_id,kind,due_at,payload) VALUES(?,?,?,?)",
                   (event_id, slot["kind"], due.isoformat(), json.dumps(payload, ensure_ascii=False)))
        break

def claim(home: Path, cfg: dict, now: datetime) -> dict | None:
    """Reserve one due event transactionally; repeated scheduler ticks won't stack windows."""
    if not cfg["enabled"] or quiet(now, cfg):
        return None
    with connect(home) as db:
        db.execute("BEGIN IMMEDIATE")
        enqueue_due(db, cfg, now)
        pending = db.execute("SELECT * FROM coach_events WHERE status='pending' ORDER BY CASE WHEN kind='commitment' THEN 0 ELSE 1 END,due_at DESC").fetchall()
        for row in pending:
            if row["lease_until"] and datetime.fromisoformat(row["lease_until"]) > now:
                return None
        for row in pending:
            due = datetime.fromisoformat(row["due_at"])
            if due.date() != now.date() or quiet(due, cfg):
                continue
            if due > now:
                continue
            if row["kind"] != "commitment" and (now-due).total_seconds()/60 > cfg["max_late_minutes"]:
                continue
            if row["last_shown"] and (now-datetime.fromisoformat(row["last_shown"])).total_seconds()/60 < cfg["retry_minutes"]:
                continue
            db.execute("UPDATE coach_events SET last_shown=?,lease_until=? WHERE event_id=?",
                       (now.isoformat(), (now+timedelta(minutes=120)).isoformat(), row["event_id"]))
            return {**dict(row), "payload": json.loads(row["payload"])}
    return None

def release(home: Path, event_id: str) -> None:
    with connect(home) as db:
        db.execute("UPDATE coach_events SET lease_until=NULL WHERE event_id=? AND status='pending'", (event_id,))

def save_reply(home: Path, cfg: dict, event_id: str, *, status: str, notes: str,
               commitment: str = "", at: str = "", ratings: dict | None = None,
               now: datetime | None = None) -> bool:
    now = now or local_now()
    if status not in STATUSES:
        raise ValueError("Invalid status")
    if status in {"critical", "substituted"} and not notes.strip():
        raise ValueError("Record the critical reason or replacement activity")
    if status == "deferred" and (not commitment.strip() or not at):
        raise ValueError("A deferral requires a specific action and another time today")
    if bool(commitment.strip()) != bool(at):
        raise ValueError("Provide both commitment and time, or neither")
    due = None
    if at:
        due = at_time(now, at)
        if due <= now or quiet(due, cfg):
            raise ValueError("Choose a future time today outside quiet hours")
    ratings = ratings or {}
    allowed = {"effort", "complexity", "interest", "initiation_difficulty", "enjoyment", "achievement"}
    if any(k not in allowed or not isinstance(v, int) or not 1 <= v <= 5 for k,v in ratings.items()):
        raise ValueError("Ratings must use recognized dimensions and 1–5")
    result = {"status": status, "notes": notes.strip(), "commitment": commitment.strip(),
              "commitment_due": due.isoformat() if due else None, "ratings": ratings,
              "source": "self_report"}
    with connect(home) as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT status FROM coach_events WHERE event_id=?", (event_id,)).fetchone()
        if row is None:
            raise ValueError("Unknown event")
        if row["status"] != "pending":
            return False  # retry does not create another commitment or overwrite a recorded answer
        if due:
            payload = {"prompt": PROMPTS[cfg["locale"]]["commitment"], "commitment": commitment.strip(),
                       "origin_event_id": event_id}
            db.execute("INSERT INTO coach_events(event_id,kind,due_at,payload) VALUES(?,?,?,?)",
                       (f"commitment:{event_id}", "commitment", due.isoformat(), json.dumps(payload, ensure_ascii=False)))
        db.execute("UPDATE coach_events SET status=?,result=?,updated_at=?,lease_until=NULL WHERE event_id=?",
                   (status, json.dumps(result, ensure_ascii=False), now.isoformat(), event_id))
    return True

def history(home: Path, limit: int = 50) -> list[dict]:
    with connect(home) as db:
        rows = db.execute("SELECT * FROM coach_events ORDER BY due_at DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for row in rows:
        record = dict(row)
        record["payload"] = json.loads(record["payload"])
        record["result"] = json.loads(record["result"]) if record["result"] else None
        out.append(record)
    return out

def popup(home: Path, cfg: dict, event: dict) -> None:
    import tkinter as tk
    from tkinter import messagebox, ttk
    he = cfg["locale"] == "he"
    root = tk.Tk()
    root.title("Self Manage — Coach")
    root.minsize(600, 520)
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    payload = event["payload"]
    details = [payload["prompt"], payload.get("base") or "", payload.get("commitment") or "", payload.get("hint") or ""]
    if payload.get("adventure"):
        details.append(payload["adventure"]["title"])
    ttk.Label(frame, text="\n\n".join(filter(None, details)), wraplength=570, justify="right" if he else "left").pack(anchor="e" if he else "w")
    ttk.Label(frame, text="מה עשית ומה גילית? / What happened?").pack(anchor="w", pady=(12,0))
    notes = tk.Text(frame, height=5, wrap="word")
    notes.pack(fill="x")
    rating_box = ttk.Frame(frame)
    rating_box.pack(fill="x", pady=6)
    rating_vars = {}
    for index,(key,label) in enumerate([("effort","מאמץ / Effort"),("complexity","מורכבות / Complexity"),("interest","עניין / Interest")]):
        ttk.Label(rating_box,text=label).grid(row=0,column=index,padx=5)
        var = tk.StringVar(value="")
        ttk.Combobox(rating_box,textvariable=var,values=["","1","2","3","4","5"],state="readonly",width=5).grid(row=1,column=index)
        rating_vars[key] = var
    status = tk.StringVar(value="unknown")
    labels = [("בוצע / Done","done"),("חלקי / Partial","partial"),("לא בוצע / Not done","not_done"),
              ("לא ידוע / Unknown","unknown"),("דחייה / Defer","deferred"),
              ("עניין קריטי / Critical","critical"),("פעילות חלופית / Substitute","substituted"),("תובנה / Reflection","reflected")]
    options = ttk.Frame(frame)
    options.pack(fill="x", pady=8)
    for i,(label,value) in enumerate(labels):
        ttk.Radiobutton(options,text=label,variable=status,value=value).grid(row=i//2,column=i%2,sticky="w")
    ttk.Label(frame, text="התחייבות מעשית / Next commitment").pack(anchor="w")
    commitment = ttk.Entry(frame)
    commitment.pack(fill="x")
    ttk.Label(frame, text="שעה היום / Time today (HH:MM)").pack(anchor="w")
    due = ttk.Entry(frame)
    due.pack(fill="x")
    def submit():
        try:
            save_reply(home,cfg,event["event_id"],status=status.get(),notes=notes.get("1.0","end"),
                       commitment=commitment.get(),at=due.get().strip(),
                       ratings={key:int(var.get()) for key,var in rating_vars.items() if var.get()})
        except (ValueError, sqlite3.Error) as exc:
            messagebox.showerror("Self Manage",str(exc),parent=root)
            return
        root.destroy()
    def close(*_):
        release(home,event["event_id"])
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    root.bind("<Escape>",close)
    ttk.Button(frame,text="שמור / Save",command=submit).pack(side="right",pady=12)
    ttk.Button(frame,text="סגור / Close",command=close).pack(side="left",pady=12)
    try:
        root.mainloop()
    finally:
        release(home,event["event_id"])

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=HOME)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Create disabled private configuration")
    sub.add_parser("tick", help="Check schedule and show at most one prompt")
    sub.add_parser("history", help="Print local journal JSON")
    sub.add_parser("review", help="Summarize recent self-reported outcomes")
    args = parser.parse_args(argv)
    home = args.home
    if args.command == "init":
        print(init_config(home))
    elif args.command == "history":
        print(json.dumps(history(home), ensure_ascii=False, indent=2))
    elif args.command == "review":
        records = history(home, 100)
        counts = {}
        ratings = {}
        for record in records:
            counts[record["status"]] = counts.get(record["status"], 0) + 1
            for key, value in (record["result"] or {}).get("ratings", {}).items():
                ratings.setdefault(key, []).append(value)
        print(json.dumps({"status_counts": counts, "average_self_reported_ratings": {k: round(sum(v)/len(v), 2) for k,v in ratings.items()}, "sample_events": len(records)}, ensure_ascii=False, indent=2))
    else:
        cfg = load_config(home)
        event = claim(home,cfg,local_now())
        if event:
            try:
                popup(home,cfg,event)
            finally:
                release(home,event["event_id"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
