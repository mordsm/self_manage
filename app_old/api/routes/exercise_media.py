from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, ExerciseMedia

router = APIRouter()

class MediaCreate(BaseModel):
    media_type: str = Field(..., pattern="^(image|video|audio)$")
    title: str | None = None
    url: str
    is_local: bool = False

class MediaOut(BaseModel):
    id: int
    media_type: str
    title: str | None
    url: str
    is_local: bool

@router.get("/api/exercises/{exercise_id}/media", response_model=list[MediaOut])
def list_media(exercise_id: int):
    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(status_code=404, detail="exercise_not_found")

        rows = db.scalars(select(ExerciseMedia).where(ExerciseMedia.exercise_id == exercise_id)).all()
        return [MediaOut(id=r.id, media_type=r.media_type, title=r.title, url=r.url, is_local=r.is_local) for r in rows]

@router.post("/api/exercises/{exercise_id}/media", response_model=MediaOut)
def add_media(exercise_id: int, payload: MediaCreate):
    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(status_code=404, detail="exercise_not_found")

        row = ExerciseMedia(
            exercise_id=exercise_id,
            media_type=payload.media_type,
            title=payload.title,
            url=payload.url,
            is_local=payload.is_local,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return MediaOut(id=row.id, media_type=row.media_type, title=row.title, url=row.url, is_local=row.is_local)

@router.delete("/api/exercises/{exercise_id}/media/{media_id}")
def delete_media(exercise_id: int, media_id: int):
    with SessionLocal() as db:
        row = db.scalar(
            select(ExerciseMedia).where(
                ExerciseMedia.id == media_id,
                ExerciseMedia.exercise_id == exercise_id,
            )
        )
        if not row:
            raise HTTPException(status_code=404, detail="media_not_found")
        db.delete(row)
        db.commit()
        return {"ok": True}
