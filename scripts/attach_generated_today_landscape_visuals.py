from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia
from scripts.landscape_visual_layout import bake_landscape_visual

GENERATED_DIR = Path(r"C:\Users\lenovo\.codex\generated_images\01a05d0d-b012-7ab0-88ea-a3225415d9a5")
STATIC_IMG_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"
DAILY_FILE = PROJECT_ROOT / "data" / "daily_exercises.json"
VISUALS = [
    ("cognitive", "Object details", "exec-5262a425-1c14-40eb-bbf1-175590907e2d.png"),
    ("cognitive", "תכנון מפוקס", "exec-e9f81fc2-948d-4ff3-be6b-b75542cefade.png"),
    ("physical", "Sinking the Three Bodily Zones", "exec-5f263e3c-883d-4807-b914-4127d6b4d387.png"),
    ("physical", "Self-massage neck", "exec-c1852a14-15ce-40fb-b069-afcf7f2b1802.png"),
    ("physical", "Posture reset standing", "exec-4dc75860-4ca8-49be-916d-46664b144f04.png"),
    ("mental", "Micro-step 10 minutes", "exec-674a6577-5205-424c-9e2f-8b08d281387a.png"),
    ("cognitive", "Timed scan", "exec-974305bf-a717-40b6-a549-99ea2c480842.png"),
    ("cognitive", "Task switching", "exec-376e35c9-4ec0-484b-b50a-c11692d38cdb.png"),
    ("cognitive", "Mental rotation", "exec-50079f74-572f-4899-a407-a5e31b2b8b5c.png"),
    ("cognitive", "Memory palace (path)", "exec-cc3fcacb-25ab-40ef-935f-422e4d61813c.png"),
    ("cognitive", "Audio N-back", "exec-6d30c1b0-4e3f-437e-837d-2dc52be9955f.png"),
]


def exercise_text(exercise: Exercise) -> list[str]:
    lines = [exercise.label]
    if exercise.notes:
        lines.append(exercise.notes)
    lines.extend(str(step) for step in (exercise.how_to or [])[:3])
    return lines[:5]


def bake_text(source: Path, target: Path, exercise: Exercise) -> None:
    bake_landscape_visual(source, target, exercise_text(exercise))


def update_daily_file(urls_by_id: dict[int, str]) -> None:
    payload = json.loads(DAILY_FILE.read_text(encoding="utf-8"))
    for item in payload.get("exercises", []):
        item_id = int(item.get("id") or 0)
        if item_id in urls_by_id:
            item["visual_asset"] = urls_by_id[item_id]
    DAILY_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    urls_by_id: dict[int, str] = {}
    attached: list[str] = []
    with SessionLocal() as db:
        for kind, label, source_name in VISUALS:
            exercise = db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.label == label))
            if not exercise:
                raise RuntimeError(f"Exercise not found: {kind}: {label}")
            target_name = f"on_demand_landscape_{exercise.slug.replace('-', '_')}.png"
            bake_text(GENERATED_DIR / source_name, STATIC_IMG_DIR / target_name, exercise)
            url = f"/static/img/{target_name}"
            existing = db.scalar(
                select(ExerciseMedia).where(ExerciseMedia.exercise_id == exercise.id, ExerciseMedia.url == url)
            )
            if not existing:
                db.add(
                    ExerciseMedia(
                        exercise_id=exercise.id,
                        media_type="image",
                        title=f"{exercise.label} landscape visual guide",
                        url=url,
                        is_local=True,
                    )
                )
            urls_by_id[exercise.id] = url
            attached.append(f"{exercise.id}: {label}")
        db.commit()
    update_daily_file(urls_by_id)
    print("attached:")
    for item in attached:
        print(f"- {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
