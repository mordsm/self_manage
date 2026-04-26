from pathlib import Path
import re
import shutil
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, Domain, ExerciseMedia
from sqlalchemy import select
from typing import Optional
from pydantic import BaseModel, Field
from sqlalchemy.orm import selectinload
import logging
logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[3]
STATIC_IMG_DIR = PROJECT_ROOT / "training_runtime" / "web" / "static" / "img"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def _safe_upload_name(filename: str) -> str:
    stem = Path(filename).stem
    suffix = Path(filename).suffix.lower()
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_").lower()
    return f"{safe_stem or 'image'}_{uuid4().hex[:8]}{suffix}"


class MediaCreateDTO(BaseModel):
    type: str = Field(..., pattern="^(video|image|audio)$")
    title: Optional[str] = None
    url: str
    is_local: bool = False
class MediaDTO(BaseModel):
    type: str                     # video|image|audio|file
    title: Optional[str] = None
    url: str
    is_local: bool = False
router = APIRouter(tags=["exercises"])


@router.post("/api/media/upload")
def upload_media_file(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="unsupported_image_type")

    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="file_is_not_an_image")

    STATIC_IMG_DIR.mkdir(parents=True, exist_ok=True)
    filename = _safe_upload_name(file.filename or "image")
    destination = STATIC_IMG_DIR / filename

    with destination.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    return {
        "url": f"/static/img/{filename}",
        "filename": filename,
        "type": "image",
    }



@router.get("/api/exercises/{exercise_id}/media")
def list_exercise_media(exercise_id: int):
    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(status_code=404, detail="exercise_not_found")

        rows = db.scalars(
            select(ExerciseMedia).where(ExerciseMedia.exercise_id == exercise_id).order_by(ExerciseMedia.id.asc())
        ).all()

        return {
            "value": [
                {
                    "id": m.id,
                    "type": m.media_type,
                    "title": m.title,
                    "url": m.url,
                    "is_local": bool(m.is_local),
                }
                for m in rows
            ],
            "count": len(rows),
        }

@router.post("/api/exercises/{exercise_id}/media")
def add_exercise_media(exercise_id: int, req: MediaCreateDTO):
    logger.info(f"add_exercise_media: exercise_id={exercise_id}, req={req}")

    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(status_code=404, detail="exercise_not_found")

        m = ExerciseMedia(
            exercise_id=exercise_id,
            media_type=req.type,
            title=req.title,
            url=req.url,
            is_local=req.is_local,
        )
        db.add(m)
        db.commit()
        db.refresh(m)

        return {
            "id": m.id,
            "type": m.media_type,
            "title": m.title,
            "url": m.url,
            "is_local": bool(m.is_local),
        }

@router.delete("/api/exercises/{exercise_id}/media/{media_id}")
def delete_exercise_media(exercise_id: int, media_id: int):
    with SessionLocal() as db:
        m = db.scalar(
            select(ExerciseMedia).where(
                ExerciseMedia.id == media_id,
                ExerciseMedia.exercise_id == exercise_id,
            )
        )
        if not m:
            raise HTTPException(status_code=404, detail="media_not_found")

        db.delete(m)
        db.commit()
        return {"ok": True}
