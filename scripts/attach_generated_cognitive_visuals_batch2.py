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
    16: ("call_JowBIOQY8m1qSAx6bMYGCcMb.png", "on_demand_teach_back.png"),
    18: ("call_cHjbW43pFKRYM2NNm5cdrVil.png", "on_demand_imagery_scene_build.png"),
    96: ("call_Gh7kcCltNZdMrnK7VchQmBSs.png", "on_demand_sound_counting.png"),
    98: ("call_If7SsGjMcX97mcq9J2jpIQYW.png", "on_demand_reverse_counting_by_3.png"),
    99: ("call_GXAnMlqzxLAxHRamhcwLSaD5.png", "on_demand_recall_5_facts_today.png"),
    100: ("call_Red3fXoAOznXRjkNznFxuPki.png", "on_demand_color_spotting.png"),
    101: ("call_SZ7ueXgGbV9kYu7e5YRKzdjj.png", "on_demand_category_switching.png"),
    102: ("call_nB4tVKNpn9kTgYbrTv5A2sUq.png", "on_demand_rule_switch_counting.png"),
    103: ("call_zel2t841ycAoBsQT5j8SVgqh.png", "on_demand_inhibit_impulse_wait_5s.png"),
    104: ("call_CY9hhCVKL4ykNnykxjbCOniQ.png", "on_demand_spaced_recall_mini.png"),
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
