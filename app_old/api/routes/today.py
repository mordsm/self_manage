# app/api/routes/today.py
from __future__ import annotations
from datetime import date
from typing import Optional, Any
import logging 
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, desc

from app_old.db.engine import SessionLocal
from app_old.db.models import Plan, PlanItem, ActionLog
from app_old.services.planner_service import generate_today_plan
from sqlalchemy.orm import selectinload
logger = logging.getLogger(__name__)
router = APIRouter(tags=["today"])

# ---- DTOs ----
class MediaDTO(BaseModel):
    type: str
    title: Optional[str] = None
    url: str

class ScoreSchemaDTO(BaseModel):
    type: str = "none"
    prompt: Optional[str] = None

class ExerciseDTO(BaseModel):
    slug: str
    label: str
    minutes_default: int
    notes: Optional[str] = None
    how_to: Optional[list[str]] = None
    measurement: Optional[str] = None
    common_mistakes: Optional[list[str]] = None
    score: ScoreSchemaDTO
    media: list[MediaDTO] = Field(default_factory=list)

class DomainDTO(BaseModel):
    slug: str
    label: str

class PlanItemDTO(BaseModel):
    plan_item_id: int
    order: int
    kind: str
    domain: DomainDTO
    exercise: ExerciseDTO
    status: str

class PlanDTO(BaseModel):
    plan_id: Optional[int] = None
    plan_date: str
    algorithm_version: str
    context_snapshot: Optional[dict[str, Any]] = None
    items: list[PlanItemDTO]

class GenerateTodayReq(BaseModel):
    overwrite: bool = True
    profile: Optional[dict[str, Any]] = None

def _status_from_last_log(last: Optional[ActionLog]) -> str:
    if not last:
        return "pending"
    if last.completed:
        return "completed"
    return "partial"

def _exercise_to_dto(ex) -> ExerciseDTO:
    logger.info ("\n\n_exercise_to_dto")
    media_list = ex.media if isinstance(getattr(ex, "media", None), list) else []
    return ExerciseDTO(
        slug=ex.slug,
        label=ex.label or ex.slug,
        minutes_default=int(ex.minutes_default or 0),
        notes=ex.notes,
        how_to=ex.how_to if isinstance(ex.how_to, list) else [],
        measurement=ex.measurement,
        common_mistakes=ex.common_mistakes if isinstance(ex.common_mistakes, list) else [],
        score=ScoreSchemaDTO(type=getattr(ex, "score_type", None) or "none", prompt=getattr(ex, "score_prompt", None)),
        media=[MediaDTO(**m) for m in media_list],   # ✅
    )


@router.get("/api/today", response_model=PlanDTO)
def get_today():
    with SessionLocal() as db:
        logger.info("get_today")
        pl = db.scalar(select(Plan).where(Plan.plan_date == date.today()))
        if not pl:
            raise HTTPException(status_code=404, detail="no_plan_for_today")
        logger.info("\n\nbefore db.scalars")
        items = db.scalars(
            select(PlanItem)
            .where(PlanItem.plan_id == pl.id)
            .order_by(PlanItem.order_index.asc())
            .options(
                selectinload(PlanItem.domain),
                selectinload(PlanItem.exercise),
            )
                  ).all()
        logger.info ("\n\nbefore out_items")
        out_items: list[PlanItemDTO] = []
        for it in items:
            last_log = db.scalar(
                select(ActionLog)
                .where(ActionLog.plan_item_id == it.id)
                .order_by(desc(ActionLog.ts))
                .limit(1)
            )
            out_items.append(
                PlanItemDTO(
                    plan_item_id=it.id,
                    order=int(it.order_index),
                    kind=it.kind,
                    domain=DomainDTO(slug=it.domain.slug, label=it.domain.label or it.domain.slug),
                    exercise=_exercise_to_dto(it.exercise),
                    status=_status_from_last_log(last_log),
                )
            )
        logger.info(f"\n\nbefore PlanDTO: {len(out_items)} items")
        return PlanDTO(
            plan_id=pl.id,
            plan_date=str(pl.plan_date),
            algorithm_version=pl.algorithm_version or "unknown",
            context_snapshot=pl.context_snapshot,
            items=out_items,
        )

@router.post("/api/today/generate", response_model=PlanDTO)
def generate_today(req: GenerateTodayReq):
    logger.info(f"generate_today: overwrite={req.overwrite}")
    try:
        generate_today_plan(
            plan_date=date.today(),
            overwrite=req.overwrite,
            context_snapshot=None,
            profile_settings=req.profile,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return get_today()
