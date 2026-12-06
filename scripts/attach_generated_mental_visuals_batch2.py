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
    29: ("call_J4VLW3IzD4kqKCdDfrusUOZT.png", "on_demand_send_1_short_message.png"),
    31: ("call_6px6iQiCOSMoj2zIAsTL3txl.png", "on_demand_self_compassion_break.png"),
    45: ("call_VzWrK4eDtRgynZ0yuLVVhqVT.png", "on_demand_music_anchor_familiar_2.png"),
    49: ("call_scyMmo5nNGGK3HFG1y8hdPmz.png", "on_demand_box_breathing_4_4_4_4_2.png"),
    51: ("call_gbLiRI3CAYmbupayLEAIuNeb.png", "on_demand_physiological_sigh_2.png"),
    52: ("call_QhBuGd8Nidii0Z9AlDSziKEi.png", "on_demand_breath_counting_1_10.png"),
    53: ("call_6CTHvoF9wTmcBn5AsCj8wQL2.png", "on_demand_nasal_only_breathing_5_min.png"),
    54: ("call_5QhQUYZIqrK0gVsrj9XyWY4V.png", "on_demand_body_scan_short.png"),
    55: ("call_Vd7Y2XOKdLyl6q8NtTIbGuYE.png", "on_demand_3_sounds_3_sensations.png"),
    56: ("call_cviYLtkDkRtuuegBAkw3Nvx2.png", "on_demand_emotion_label_one_word.png"),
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
