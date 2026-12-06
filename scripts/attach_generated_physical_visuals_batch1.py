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

VISUALS = [
    ("Dead bug", "call_8MlVzeDiaSvyoZrAWQYE1DXg.png", "on_demand_dead_bug.png"),
    ("Self-massage hands", "call_3t8GI2nttAFga5tRI5T604AW.png", "on_demand_self_massage_hands.png"),
    ("Brisk walk", "call_iqqfYDLeuwXuqb2lHsbMI1d2.png", "on_demand_brisk_walk.png"),
    ("Stairs intervals (light)", "call_bb2duYWfF3INzCdqRiWUEDMj.png", "on_demand_stairs_intervals_light.png"),
    ("Push/Pull/Legs (bodyweight)", "call_cPPZXsBwWLqvo2yw38P4nVWN.png", "on_demand_push_pull_legs_bodyweight.png"),
    ("Sit-to-stand", "call_aBTCGjqnKEXM3BIye4jU8OvB.png", "on_demand_sit_to_stand.png"),
    ("Full-body mobility", "call_AVZCyWiKnqjj1Me11K7lcQf9.png", "on_demand_full_body_mobility.png"),
    ("Hip openers", "call_bjP65WbKkmOoBLbyc1gTncMg.png", "on_demand_hip_openers.png"),
    ("Easy stretch", "call_dUNGjvyqanXC9MDwAzfJ0jH5.png", "on_demand_easy_stretch.png"),
    ("Breath + slow walk", "call_RfIMvhDATYQDO437nYrQvf4i.png", "on_demand_breath_slow_walk.png"),
]


def main() -> int:
    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    attached: list[str] = []

    with SessionLocal() as db:
        for label, source_name, target_name in VISUALS:
            source = GENERATED_DIR / source_name
            target = STATIC_IMG_DIR / target_name
            shutil.copy2(source, target)
            copied.append(target_name)

            exercises = db.scalars(
                select(Exercise).where(
                    Exercise.kind == "physical",
                    Exercise.label == label,
                )
            ).all()

            for exercise in exercises:
                url = f"/static/img/{target_name}"
                existing = db.scalar(
                    select(ExerciseMedia).where(
                        ExerciseMedia.exercise_id == exercise.id,
                        ExerciseMedia.url == url,
                    )
                )
                if not existing:
                    db.add(
                        ExerciseMedia(
                            exercise_id=exercise.id,
                            media_type="image",
                            title=f"{exercise.label} visual guide",
                            url=url,
                            is_local=True,
                        )
                    )
                attached.append(f"{exercise.id}:{exercise.label}")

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
