from __future__ import annotations

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia


def main() -> int:
    ids = [1, 2, 3, 4, 5, 6, 11, 12, 15, 17, 30, 39, 44, 75]
    with SessionLocal() as db:
        rows = db.execute(
            select(Exercise.id, Exercise.label, ExerciseMedia.url)
            .join(ExerciseMedia, ExerciseMedia.exercise_id == Exercise.id)
            .where(Exercise.id.in_(ids))
            .order_by(Exercise.id, ExerciseMedia.id)
        ).all()
    print(json.dumps([{"id": row.id, "label": row.label, "url": row.url} for row in rows], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
