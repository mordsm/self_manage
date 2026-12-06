from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia

VISUALS = {
    39: "/static/img/on_demand_single_leg_balance.png",
    44: "/static/img/on_demand_wall_posture_reset.png",
    75: "/static/img/on_demand_calf_raises.png",
    30: "/static/img/on_demand_small_talk_interaction.png",
}


def main() -> int:
    attached: list[str] = []
    with SessionLocal() as db:
        for exercise_id, url in VISUALS.items():
            exercise = db.get(Exercise, exercise_id)
            if not exercise:
                continue
            existing = db.scalar(
                select(ExerciseMedia).where(
                    ExerciseMedia.exercise_id == exercise_id,
                    ExerciseMedia.url == url,
                )
            )
            if not existing:
                db.add(
                    ExerciseMedia(
                        exercise_id=exercise_id,
                        media_type="image",
                        title=f"{exercise.label} visual guide",
                        url=url,
                        is_local=True,
                    )
                )
            attached.append(f"{exercise_id}:{exercise.label}")
        db.commit()

    for item in attached:
        print(item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
