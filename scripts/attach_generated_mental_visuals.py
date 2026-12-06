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
    19: ("call_ilNEq8WqbVQ8ap7SsoZ8kdeZ.png", "on_demand_box_breathing_4x4.png"),
    20: ("call_3qEedgtxjXY0O3KoJbk2jyaS.png", "on_demand_physiological_sigh_x10.png"),
    21: ("call_0lmMlHExoOck84pnMzJvGdu7.png", "on_demand_music_anchor_familiar.png"),
    22: ("call_jrg9cQxr3JqMruMev6M6d5SB.png", "on_demand_gratitude_3.png"),
    23: ("call_DPEpSPAPcRCrueBKcLN3xRky.png", "on_demand_micro_step_10_minutes.png"),
    24: ("call_YD4ZfUURWSMsuYnSpTbFWy4y.png", "on_demand_if_then_plan.png"),
    25: ("call_C3rJXW2MqEs2VJ2DTiH1ZQ6Y.png", "on_demand_name_it_to_tame_it.png"),
    26: ("call_MQyayh2ah5ufoLa5vxuzpu0W.png", "on_demand_journal_5_lines.png"),
    27: ("call_Bfh6lWj2Ega7y7hfrEmF2qqT.png", "on_demand_thought_record_light.png"),
    28: ("call_rhh9bTWixZ48INp12jCWlttE.png", "on_demand_reappraise_1_situation.png"),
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
