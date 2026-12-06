from __future__ import annotations

import shutil
import sys
from pathlib import Path

from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia

GENERATED_DIR = Path(r"C:\Users\lenovo\.codex\generated_images\01a05d0d-b012-7ab0-88ea-a3225415d9a5")
STATIC_IMG_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"

VISUALS = [
    ("Swinging the Tail", "exec-d9a380d6-6511-404a-a2e1-3fe3f45fa53b.png", "on_demand_swinging_the_tail.png"),
    ("Slow walk (attention on feet)", "exec-f8a744c2-30c2-4570-a68a-96c4bdd28538.png", "on_demand_slow_walk_feet.png"),
    ("Shoulder rolls", "exec-04332e3b-784b-4869-b039-e911774f1633.png", "on_demand_shoulder_rolls.png"),
    ("Hip circles", "exec-697324bc-8ded-44ca-8432-fa4dd6e84d4b.png", "on_demand_hip_circles.png"),
    ("Wall push-ups", "exec-b8e953d5-0e62-4952-89b1-ae17db5255b9.png", "on_demand_wall_pushups.png"),
    ("Legs up the wall (short)", "exec-e71d870f-20c6-4d15-874d-ebdd98644c5e.png", "on_demand_legs_up_wall.png"),
    ("Shake limbs gently", "exec-d54d4261-6f10-46a5-a7a5-e9b861856a63.png", "on_demand_shake_limbs.png"),
    ("Ankle mobility", "exec-d349c3bc-bc87-4e41-adb2-66d239c71024.png", "on_demand_ankle_mobility.png"),
    ("Spine flex/extend", "exec-45e2ecc8-3e78-441e-af44-c7585fcb9382.png", "on_demand_spine_flex_extend.png"),
    ("March in place", "exec-a185a6a5-a7f0-4bd0-9006-6a708cf2b6a6.png", "on_demand_march_in_place.png"),
]


def main() -> int:
    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    attached: list[str] = []

    with SessionLocal() as db:
        for label, source_name, target_name in VISUALS:
            shutil.copy2(GENERATED_DIR / source_name, STATIC_IMG_DIR / target_name)
            exercises = db.scalars(
                select(Exercise).where(Exercise.kind == "physical", Exercise.label == label)
            ).all()
            if not exercises:
                raise RuntimeError(f"Physical exercise not found: {label}")

            url = f"/static/img/{target_name}"
            for exercise in exercises:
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
                attached.append(f"{exercise.id}: {exercise.label}")
        db.commit()

    print("attached:")
    for item in attached:
        print(f"- {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
