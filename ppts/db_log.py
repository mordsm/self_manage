from __future__ import annotations

import sys
from pathlib import Path
from datetime import date, datetime, timezone

ROOT = Path(__file__).resolve().parents[1]  # C:\workspace\self_manage
sys.path.insert(0, str(ROOT))

from sqlalchemy import select
from db.engine import SessionLocal
from db.models import Plan, PlanItem, ActionLog  # assumes these exist


def _parse_numbers(s: str) -> list[int]:
    # accepts: "1 3 5" or "1,3,5"
    s = (s or "").strip().replace(",", " ")
    if not s:
        return []
    out = []
    for tok in s.split():
        if tok.isdigit():
            out.append(int(tok))
    return out


def _prompt_score_for(ex) -> float | None:
    """
    Ask one question based on ex.score_type.
    score_type: none | count | scale_1_5 | scale_1_10
    Returns float or None.
    """
    st = getattr(ex, "score_type", None) or "none"
    prompt = getattr(ex, "score_prompt", None) or "score"

    if st == "none":
        return None

    if st == "count":
        raw = input(f"{prompt} (number, Enter=skip): ").strip()
        if raw == "":
            return None
        try:
            return float(int(raw))
        except Exception:
            print("Invalid number. Saved as skip.")
            return None

    if st == "scale_1_5":
        raw = input(f"{prompt} (1-5, Enter=skip): ").strip()
        if raw == "":
            return None
        try:
            v = int(raw)
            if 1 <= v <= 5:
                return float(v)
        except Exception:
            pass
        print("Invalid 1-5. Saved as skip.")
        return None

    if st == "scale_1_10":
        raw = input(f"{prompt} (1-10, Enter=skip): ").strip()
        if raw == "":
            return None
        try:
            v = int(raw)
            if 1 <= v <= 10:
                return float(v)
        except Exception:
            pass
        print("Invalid 1-10. Saved as skip.")
        return None

    # unknown score_type
    raw = input(f"{prompt} (Enter=skip): ").strip()
    if raw == "":
        return None
    try:
        return float(raw)
    except Exception:
        return None


def log_today_db():
    today = date.today()

    with SessionLocal() as db:
        plan = db.scalar(select(Plan).where(Plan.plan_date == today))
        if not plan:
            print("No DB plan for today.")
            print("Run: python .\\ppts.py today")
            return

        items = db.scalars(
            select(PlanItem).where(PlanItem.plan_id == plan.id).order_by(PlanItem.order_index.asc())
        ).all()

        if not items:
            print("Today's plan exists but has no items.")
            return

        print("")
        print("Log from today's DB plan:")
        for idx, it in enumerate(items, start=1):
            ex = it.exercise
            dom = it.domain
            print(f"{idx}. {it.kind} | {dom.slug} | {ex.label} ({ex.slug}) | {it.minutes_planned} min")
        print("0. cancel")
        print("")

        raw = input("Choose completed item numbers (e.g. 1 3 5) or Enter=none: ").strip()
        if raw == "0":
            print("Canceled.")
            return

        chosen = _parse_numbers(raw)
        chosen = sorted(set([n for n in chosen if 1 <= n <= len(items)]))

        if not chosen:
            print("Nothing logged (all skipped by default).")
            return

        now = datetime.now(timezone.utc)

        for n in chosen:
            it = items[n - 1]
            ex = it.exercise
            dom = it.domain

            print("")
            print(f"Item {n}: {it.kind} | {dom.slug} | {ex.label} ({ex.slug})")

            # optional: ask minutes actually done (default planned)
            minutes_raw = input(f"Minutes done [default: {it.minutes_planned}] (Enter=default): ").strip()
            if minutes_raw == "":
                minutes_done = int(it.minutes_planned)
            else:
                try:
                    minutes_done = int(minutes_raw)
                except Exception:
                    minutes_done = int(it.minutes_planned)

            score_val = _prompt_score_for(ex)

            completed_raw = input("completed? [default: NO] (y/yes to confirm): ").strip().lower()
            completed = completed_raw in ("y", "yes")

            note = input("notes (optional, Enter=skip): ").strip()
            if note == "":
                note = None

            db.add(
                ActionLog(
                    ts=now,
                    kind=it.kind,
                    domain_id=it.domain_id,
                    exercise_id=it.exercise_id,
                    plan_item_id=it.id,
                    minutes=minutes_done,
                    score_value=score_val,
                    completed=completed,
                    notes=note,
                )
            )

        db.commit()
        print("")
        print("✔ actions saved to DB")
