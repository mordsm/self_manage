
from typing import Optional, List
from fastapi import APIRouter
from sqlalchemy import select


import csv
import io
from starlette.responses import StreamingResponse
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise,  ExerciseMedia

router = APIRouter(tags=["exercises"])
@router.get("/api/exercises/export")
def export_exercises():
    with SessionLocal() as db:
        rows = db.scalars(select(Exercise)).all()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "id",
            "kind",
            "domain",
            "slug",
            "label",
            "minutes_default",
            "difficulty",
            "notes",
        ])

        for ex in rows:
            writer.writerow([
                ex.id,
                ex.kind,
                ex.domain.slug if ex.domain else "",
                ex.slug,
                ex.label,
                ex.minutes_default,
                ex.difficulty_level,
                ex.notes,
            ])

        output.seek(0)

        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=exercises.csv"},
        )

