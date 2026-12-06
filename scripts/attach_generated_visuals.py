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
    1: ("call_dtH4Y4hGy3NzXkd4a6LNqAPj.png", "on_demand_single_task_sprint.png"),
    2: ("call_F5Yj7LXM4w1YqOwXRJLbjiyV.png", "on_demand_distraction_control_drill.png"),
    3: ("call_fngUAZFUhNGHOXqrSztDWKcB.png", "on_demand_digits_backward.png"),
    4: ("call_IJrHJFro2VyvJ7htgZIWUU8h.png", "on_demand_nback_basic.png"),
    5: ("call_y5BbRZvah6062Lwp1Z4y5yum.png", "on_demand_reaction_taps.png"),
    6: ("call_CcNy2ls7Rz9IAFerk72u4Fyj.png", "on_demand_timed_scan.png"),
    11: ("call_M83uXms8uLtnSQazQXApkRdd.png", "on_demand_audio_nback.png"),
    12: ("call_gjQO2ejBO4qPlU2oyXayeWlN.png", "on_demand_sound_discrimination.png"),
    15: ("call_ymMHgyqau5gxdBXxfIIqMvB9.png", "on_demand_spaced_recall.png"),
    17: ("call_1zNP6d4vkrLcsutOhdpneDOT.png", "on_demand_alternative_uses.png"),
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
            if existing:
                attached.append(f"{exercise_id}:{exercise.label}")
                continue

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
