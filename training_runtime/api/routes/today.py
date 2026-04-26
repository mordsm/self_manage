# app/api/routes/today.py
from __future__ import annotations

from datetime import date
import logging
from typing import Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload

from app_old.db.models import ActionLog, Exercise, Plan, PlanItem
from app_old.services.planner_service import generate_today_plan
from core.db import SessionLocal

logger = logging.getLogger(__name__)
router = APIRouter(tags=["today"])


class MediaDTO(BaseModel):
    id: Optional[int] = None
    type: str
    title: Optional[str] = None
    url: str
    is_local: bool = False


class ScoreSchemaDTO(BaseModel):
    type: str = "none"
    prompt: Optional[str] = None


class ExerciseDTO(BaseModel):
    id: int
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
    plan_date: str
    algorithm_version: str
    context_snapshot: Optional[dict[str, Any]] = None
    items: list[PlanItemDTO]


class GenerateTodayReq(BaseModel):
    overwrite: bool = True


def _status_from_last_log(last: Optional[ActionLog]) -> str:
    if not last:
        return "pending"
    if last.completed:
        return "completed"
    return "partial"


def _exercise_to_dto(ex: Exercise) -> ExerciseDTO:
    media_items = getattr(ex, "media_items", None) or []
    return ExerciseDTO(
        id=ex.id,
        slug=ex.slug,
        label=ex.label or ex.slug,
        minutes_default=int(ex.minutes_default or 0),
        notes=ex.notes,
        how_to=ex.how_to if isinstance(ex.how_to, list) else [],
        measurement=ex.measurement,
        common_mistakes=ex.common_mistakes if isinstance(ex.common_mistakes, list) else [],
        score=ScoreSchemaDTO(
            type=getattr(ex, "score_type", None) or "none",
            prompt=getattr(ex, "score_prompt", None),
        ),
        media=[
            MediaDTO(
                id=m.id,
                type=m.media_type,
                title=m.title,
                url=m.url,
                is_local=bool(m.is_local),
            )
            for m in media_items
        ],
    )


@router.get("/api/today", response_model=PlanDTO)
def get_today():
    with SessionLocal() as db:
        logger.info("get_today")
        pl = db.scalar(select(Plan).where(Plan.plan_date == date.today()))
        if not pl:
            return {
                "plan_date": "",
                "algorithm_version": "db_v1",
                "context_snapshot": None,
                "items": [],
            }

        items = db.scalars(
            select(PlanItem)
            .where(PlanItem.plan_id == pl.id)
            .order_by(PlanItem.order_index.asc())
            .options(
                selectinload(PlanItem.domain),
                selectinload(PlanItem.exercise).selectinload(Exercise.media_items),
            )
        ).all()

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
                    domain=DomainDTO(
                        slug=it.domain.slug,
                        label=it.domain.label or it.domain.slug,
                    ),
                    exercise=_exercise_to_dto(it.exercise),
                    status=_status_from_last_log(last_log),
                )
            )

        return PlanDTO(
            plan_date=str(pl.plan_date),
            algorithm_version=pl.algorithm_version or "unknown",
            context_snapshot=pl.context_snapshot,
            items=out_items,
        )


@router.post("/api/today/generate", response_model=PlanDTO)
def generate_today(req: Optional[GenerateTodayReq] = None):
    overwrite = bool(req.overwrite) if req is not None else False
    logger.info("generate_today: overwrite=%s", overwrite)
    generate_today_plan(
        plan_date=date.today(),
        overwrite=overwrite,
        context_snapshot=None,
    )
    return get_today()
