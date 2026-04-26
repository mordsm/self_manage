import json
import csv
import io
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, Domain

router = APIRouter()

@router.get("/api/exercises/export/csv")
def export_exercises_csv():
    with SessionLocal() as db:
        rows = db.execute(
            select(
                Exercise.id,
                Exercise.kind,
                Domain.slug.label("domain_slug"),
                Exercise.slug,
                Exercise.label,
                Exercise.minutes_default,
                Exercise.difficulty_level,
                Exercise.notes,
                Exercise.measurement,
                Exercise.score_type,
                Exercise.score_prompt,
                Exercise.is_active,
                Exercise.how_to,
                Exercise.common_mistakes,
            ).join(Domain, Exercise.domain_id == Domain.id)
        ).all()

    output = io.StringIO(newline="")
    w = csv.writer(output)

    w.writerow([
        "id","kind","domain_slug","slug","label","minutes_default","difficulty_level",
        "notes","measurement","score_type","score_prompt","is_active",
        "how_to_json","common_mistakes_json",
    ])

    for r in rows:
        r = list(r)
        # last two are JSONB fields
        r[-2] = json.dumps(r[-2], ensure_ascii=False)  # how_to
        r[-1] = json.dumps(r[-1], ensure_ascii=False)  # common_mistakes
        w.writerow(r)

    csv_bytes = ("\ufeff" + output.getvalue()).encode("utf-8")
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=exercises.csv"},
    )
