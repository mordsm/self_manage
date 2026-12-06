from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import argparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import exists, select

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", default=None)
    parser.add_argument("--limit", default=10, type=int)
    args = parser.parse_args()

    conditions = [Exercise.is_active == True, ~exists().where(ExerciseMedia.exercise_id == Exercise.id)]
    if args.kind:
        conditions.append(Exercise.kind == args.kind)

    with SessionLocal() as db:
        rows = db.execute(
            select(
                Exercise.id,
                Exercise.kind,
                Exercise.slug,
                Exercise.label,
                Exercise.notes,
                Exercise.how_to,
            )
            .where(*conditions)
            .order_by(Exercise.id)
            .limit(args.limit)
        ).all()

    payload = json.dumps(
            [
                {
                    "id": row.id,
                    "kind": row.kind,
                    "slug": row.slug,
                    "label": row.label,
                    "notes": row.notes,
                    "how_to": row.how_to,
                }
                for row in rows
            ],
            ensure_ascii=False,
            indent=2,
        )
    if os.name == "nt":
        sys.stdout.buffer.write(payload.encode("utf-8"))
        sys.stdout.buffer.write(b"\n")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
