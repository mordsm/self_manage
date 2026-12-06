from __future__ import annotations

import shutil
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia

GENERATED_DIR = Path(
    r"C:\Users\lenovo\.codex\generated_images\01a05d0d-b012-7ab0-88ea-a3225415d9a5"
)
STATIC_IMG_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"

VISUALS = {
    105: ("call_ykiQzkfyu6LmsqjPiIx5jCtp.png", "on_demand_read_2min_recall.png"),
    106: ("call_JbhJRB6mjLCBvg6uYZ9VUa3z.png", "on_demand_tapping_patterns.png"),
    107: ("call_KBUsOh55D0N5n78iKWGqYruR.png", "on_demand_object_details.png"),
    108: ("call_NbdptRSCGirgeM2qyRM0mYOg.png", "on_demand_animals_a_z.png"),
    109: ("call_R1H3GybLtehcL2bvzvfOKWET.png", "on_demand_opposite_hand_leg_move.png"),
    110: ("call_AbrghqsCkwQnipPpamnJsQ1f.png", "on_demand_time_estimation.png"),
    111: ("call_NoeysOlemCQhogcJbtSgvpqe.png", "on_demand_shopping_list_7_items.png"),
    112: ("call_lq0FJPSdUsDKHfnHXoOtTZgU.png", "on_demand_mental_room_map.png"),
    113: ("call_2L9cqHk6AvhqJ9eY6CAafB4R.png", "on_demand_one_task_5_minutes.png"),
}


def main() -> int:
    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    attached: list[str] = []

    with SessionLocal() as db:
        for exercise_id, (source_name, target_name) in VISUALS.items():
            source = GENERATED_DIR / source_name
            target = STATIC_IMG_DIR / target_name
            shutil.copy2(source, target)
            copied.append(target_name)

            exercise = db.get(Exercise, exercise_id)
            if not exercise:
                continue

            url = f"/static/img/{target_name}"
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

    print("copied:")
    for name in copied:
        print(f"- {name}")
    print("attached:")
    for label in attached:
        print(f"- {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
