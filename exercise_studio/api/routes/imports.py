from fastapi import APIRouter, UploadFile, File, HTTPException
from sqlalchemy import select

import csv
import io

from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise

router = APIRouter(tags=["imports"])


@router.post("/api/exercises/import")
async def import_exercises(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    content = await file.read()

    try:
        decoded = content.decode("utf-8")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file encoding")

    reader = csv.DictReader(io.StringIO(decoded))

    created = 0
    updated = 0

    with SessionLocal() as db:
        for row in reader:
            slug = row.get("slug")
            if not slug:
                continue

            existing = db.scalar(
                select(Exercise).where(Exercise.slug == slug)
            )

            if existing:
                # UPDATE
                existing.kind = row.get("kind")
                existing.label = row.get("label")
                existing.minutes_default = _to_int(row.get("minutes_default"))
                existing.difficulty_level = row.get("difficulty")
                existing.notes = row.get("notes")

                updated += 1
            else:
                # CREATE
                ex = Exercise(
                    slug=slug,
                    kind=row.get("kind"),
                    label=row.get("label"),
                    minutes_default=_to_int(row.get("minutes_default")),
                    difficulty_level=row.get("difficulty"),
                    notes=row.get("notes"),
                )
                db.add(ex)
                created += 1

        db.commit()

    return {
        "status": "ok",
        "created": created,
        "updated": updated,
    }


def _to_int(value):
    try:
        return int(value) if value else None
    except Exception:
        return None