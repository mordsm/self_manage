from __future__ import annotations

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
VISUALS = [
    ("mental", "Mindful standing", "exec-bb81d669-ae04-4570-b095-eef328c92aef.png"),
    ("mental", "Eyes-closed listening", "exec-ffa29e7f-14f3-4714-bbaa-d2fc3d94563b.png"),
    ("mental", "Stillness challenge (2 min)", "exec-3b6513ac-22f6-4c06-b8df-f64bf27111ae.png"),
    ("mental", "Calm visual anchor", "exec-16ca08b2-d2f6-42c0-a4d3-d6217a896d0a.png"),
    ("mental", "Coherent breathing (6 bpm)", "exec-bb94f65e-7a31-4442-b7a1-f06e4706e011.png"),
    ("cognitive", "Single-task sprint", "exec-a4d072ce-ef2a-428c-817d-00aafa057f8e.png"),
    ("cognitive", "Distraction control drill", "exec-1a5d87ff-80d2-41b7-9f34-0afbda315bc0.png"),
    ("cognitive", "Digits backward", "exec-68bb16b4-4966-4666-bd82-d969ed9aac58.png"),
    ("cognitive", "N-back (basic)", "exec-38e051ba-fc0f-4075-869c-3df4bc2d7db6.png"),
    ("cognitive", "Reaction taps", "exec-4dd77bfa-0975-4410-90d2-95739142a6c4.png"),
    ("physical", "Band pull-aparts", "exec-41b74dff-7f6e-4f83-83d0-b9c3686dbefb.png"),
    ("physical", "Lying knee sways", "exec-2e18b10d-8f55-4741-b620-c66898046a01.png"),
    ("physical", "Arm swings relaxed", "exec-9aadd6d6-3b50-46cb-850e-2026cdd8fb1e.png"),
    ("physical", "Heel-to-toe walk", "exec-451e8865-3997-4384-a046-a8716d9513bb.png"),
    ("physical", "Wall sit (supported)", "exec-b8763e39-f9c8-4d71-ad9b-fb88ba1607be.png"),
]


def text_lines(exercise: Exercise) -> list[str]:
    lines = [exercise.label]
    if exercise.notes:
        lines.append(exercise.notes)
    lines.extend(str(step) for step in (exercise.how_to or [])[:3])
    return lines[:5]


def bake_text(source: Path, target: Path, exercise: Exercise) -> None:
    bake_landscape_visual(source, target, text_lines(exercise))


def main() -> int:
    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    attached: list[str] = []
    with SessionLocal() as db:
        for kind, label, source_name in VISUALS:
            exercise = db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.label == label))
            if not exercise:
                raise RuntimeError(f"Exercise not found: {kind}: {label}")
            target_name = f"on_demand_landscape_{exercise.slug.replace('-', '_')}.png"
            target = STATIC_IMG_DIR / target_name
            bake_text(GENERATED_DIR / source_name, target, exercise)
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
            attached.append(f"{exercise.id}: {label}")
        db.commit()
    print("attached:")
    for item in attached:
        print(f"- {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
