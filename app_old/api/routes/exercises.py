# app/api/routes/exercises.py
from __future__ import annotations

from typing import Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import logging
import csv
import io
from starlette.responses import StreamingResponse
from app_old.db.engine import SessionLocal
from app_old.db.models import Exercise, Domain, ExerciseMedia

router = APIRouter(tags=["exercises"])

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


class ExerciseCreateDTO(BaseModel):
    kind: str
    domain_slug: str
    slug: str
    label: str
    minutes_default: int = 8
    difficulty_level: int = Field(default=1, ge=1, le=10)
    notes: Optional[str] = None
    how_to: Optional[List[str]] = None
    measurement: Optional[str] = None
    common_mistakes: Optional[List[str]] = None
    score_type: Optional[str] = "none"
    score_prompt: Optional[str] = None
    is_active: bool = True
    media: List[MediaCreateDTO] = Field(default_factory=list)

class ExerciseCreate(BaseModel):
    kind: str
    domain_slug: str
    slug: str
    label: str
    minutes_default: int = 5
    difficulty_level: int = Field(default=1, ge=1, le=10)
    notes: Optional[str] = None
    how_to: List[str] = Field(default_factory=list)
    measurement: Optional[str] = None
    common_mistakes: List[str] = Field(default_factory=list)
    score_type: str = "none"
    score_prompt: Optional[str] = None
    is_active: bool = True
    media: List[MediaDTO] = Field(default_factory=list)   # ✅ HERE

class ExerciseUpdate(BaseModel):
    label: Optional[str] = None
    minutes_default: Optional[int] = None
    notes: Optional[str] = None
    measurement: Optional[str] = None
    how_to: Optional[List[str]] = None
    common_mistakes: Optional[List[str]] = None
    difficulty_level: Optional[int] = Field(default=None, ge=1, le=10)
    score_type: Optional[str] = None
    score_prompt: Optional[str] = None
    is_active: Optional[bool] = None
    media: Optional[List[MediaDTO]] = None                # ✅ allow update too
logger = logging.getLogger(__name__)





@router.get("/api/exercises")
def list_exercises():
    logger.info("list_exercises")
    with SessionLocal() as db:
       q = (
    select(Exercise)
    .options(selectinload(Exercise.media_items)))
    rows = db.scalars(q).all()
    return [
            {
                "id": x.id,
                "kind": x.kind,
                "slug": x.slug,
                "label": x.label,
                "minutes_default": x.minutes_default,
                "difficulty_level": x.difficulty_level,
                "notes": x.notes,
                "how_to": x.how_to or [],
                "measurement": x.measurement,
                "common_mistakes": x.common_mistakes or [],
                "score_type": x.score_type,
                "score_prompt": x.score_prompt,
                "is_active": x.is_active,
                "media": [
                    {
                        "id": m.id,
                        "type": m.media_type,
                        "title": m.title,
                        "url": m.url,
                        "is_local": m.is_local,
                    }
                    for m in (x.media_items or [])
                ],
                     # ✅
                "domain": {"slug": x.domain.slug, "label": x.domain.label},
            }
            for x in rows
        ]

@router.get("/api/exercises/{exercise_id}")
def get_exercise(exercise_id: int):
    logger.info(f"get_exercise: exercise_id={exercise_id}")
    with SessionLocal() as db:
        x = db.scalar(select(Exercise).where(Exercise.id == exercise_id).options(selectinload(Exercise.domain)))
        if not x:
            raise HTTPException(404, "exercise_not_found")
        return {
            "id": x.id,
            "kind": x.kind,
            "slug": x.slug,
            "label": x.label,
            "minutes_default": x.minutes_default,
            "difficulty_level": x.difficulty_level,
            "notes": x.notes,
            "how_to": x.how_to or [],
            "measurement": x.measurement,
            "common_mistakes": x.common_mistakes or [],
            "score_type": x.score_type,
            "score_prompt": x.score_prompt,
            "is_active": x.is_active,
            "media": [
                {
                    "id": m.id,
                    "type": m.media_type,
                    "title": m.title,
                    "url": m.url,
                    "is_local": m.is_local,
                }
                for m in (x.media_items or [])
            ],
                        # ✅
            "domain": {"slug": x.domain.slug, "label": x.domain.label},
        }

@router.post("/api/exercises")
def create_exercise(req: ExerciseCreateDTO):
    with SessionLocal() as db:
        # 1) domain
        dom = db.scalar(select(Domain).where(Domain.slug == req.domain_slug))
        if not dom:
            # either raise OR auto-create
            dom = Domain(kind=req.kind, slug=req.domain_slug, label=req.domain_slug.title(), is_active=True)
            db.add(dom)
            db.flush()

        # 2) exercise (NO media= here!)
        ex = Exercise(
            kind=req.kind,
            domain_id=dom.id,
            slug=req.slug,
            label=req.label,
            minutes_default=req.minutes_default,
            difficulty_level=req.difficulty_level,
            notes=req.notes,
            how_to=req.how_to,
            measurement=req.measurement,
            common_mistakes=req.common_mistakes,
            score_type=req.score_type,
            score_prompt=req.score_prompt,
            is_active=req.is_active,
        )
        db.add(ex)
        db.flush()  # ex.id is now available

        # 3) media rows
        for m in req.media:
            db.add(ExerciseMedia(
                exercise_id=ex.id,
                media_type=m.type,
                title=m.title,
                url=m.url,
                is_local=m.is_local,
            ))

        db.commit()
        db.refresh(ex)
        return {"id": ex.id}


@router.put("/api/exercises/{exercise_id}")
def update_exercise(exercise_id: int, req: ExerciseUpdate):
    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(404, "exercise_not_found")

        for field, value in req.model_dump(exclude_unset=True).items():
            if field == "media" and value is not None:
                ex.media = [m.model_dump() for m in value]
            else:
                setattr(ex, field, value)

        db.commit()
        return {"ok": True}
    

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
