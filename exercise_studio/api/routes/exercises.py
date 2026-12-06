# app/api/routes/exercises.py
from __future__ import annotations

from typing import Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
import logging
import csv
import io
import re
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
    i18n: Optional[dict] = None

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
    i18n: Optional[dict] = None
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
    i18n: Optional[dict] = None
    media: Optional[List[MediaDTO]] = None                # ✅ allow update too
logger = logging.getLogger(__name__)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return slug[:120] or "exercise"


def _unique_slug(db, kind: str, base_slug: str) -> str:
    slug = base_slug
    counter = 2
    while db.scalar(select(Exercise).where(Exercise.kind == kind, Exercise.slug == slug)):
        suffix = f"-{counter}"
        slug = f"{base_slug[:120 - len(suffix)]}{suffix}"
        counter += 1
    return slug


def _exercise_i18n(ex: Exercise) -> dict:
    prereq = ex.prereq if isinstance(ex.prereq, dict) else {}
    i18n = prereq.get("i18n")
    return i18n if isinstance(i18n, dict) else {}


def _set_exercise_i18n(ex: Exercise, i18n: Optional[dict]) -> None:
    prereq = dict(ex.prereq or {})
    if i18n:
        prereq["i18n"] = i18n
    else:
        prereq.pop("i18n", None)
    ex.prereq = prereq or None



@router.get("/api/domains")
def list_domains():
    with SessionLocal() as db:
        rows = db.scalars(select(Domain).order_by(Domain.kind.asc(), Domain.label.asc())).all()
        return [
            {
                "id": d.id,
                "kind": d.kind,
                "slug": d.slug,
                "label": d.label,
                "is_active": d.is_active,
            }
            for d in rows
        ]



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
                "i18n": _exercise_i18n(x),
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


@router.get("/api/exercises/cardio-candidates")
def list_cardio_candidates():
    logger.info("list_cardio_candidates")
    with SessionLocal() as db:
        rows = db.scalars(
            select(Exercise)
            .join(Domain, Exercise.domain_id == Domain.id)
            .where(
                Exercise.kind == "physical",
                Exercise.is_active == True,
                Domain.slug == "cardio",
            )
            .order_by(Exercise.difficulty_level.asc(), Exercise.minutes_default.asc(), Exercise.id.asc())
        ).all()
        candidates = []
        for x in rows:
            measurement = x.measurement or ""
            if "rpe" not in measurement.lower():
                continue
            candidates.append(
                {
                    "id": x.id,
                    "kind": x.kind,
                    "slug": x.slug,
                    "label": x.label,
                    "minutes_default": x.minutes_default,
                    "difficulty_level": x.difficulty_level,
                    "measurement": measurement,
                    "domain": {"slug": x.domain.slug, "label": x.domain.label},
                }
            )
        return candidates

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
            "i18n": _exercise_i18n(x),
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

        slug = req.slug.strip() if req.slug else ""
        if not slug:
            slug = _slugify(req.label)
        slug = _unique_slug(db, req.kind, slug)

        # 2) exercise (NO media= here!)
        ex = Exercise(
            kind=req.kind,
            domain_id=dom.id,
            slug=slug,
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
        _set_exercise_i18n(ex, req.i18n)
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

        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail="exercise_slug_already_exists") from exc
        db.refresh(ex)
        return {"id": ex.id, "slug": ex.slug, "label": ex.label}


@router.put("/api/exercises/{exercise_id}")
def update_exercise(exercise_id: int, req: ExerciseUpdate):
    with SessionLocal() as db:
        ex = db.scalar(select(Exercise).where(Exercise.id == exercise_id))
        if not ex:
            raise HTTPException(404, "exercise_not_found")

        for field, value in req.model_dump(exclude_unset=True).items():
            if field == "media" and value is not None:
                ex.media = [m.model_dump() for m in value]
            elif field == "i18n":
                _set_exercise_i18n(ex, value)
            else:
                setattr(ex, field, value)

        db.commit()
        return {"ok": True}
    
