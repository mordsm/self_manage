# app/api/routes/today.py
from __future__ import annotations

from datetime import date
import logging
import os
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload
from dotenv import load_dotenv

from app_old.db.models import ActionLog, Exercise, Plan, PlanItem
from app_old.services.planner_service import generate_today_plan
from core.db import SessionLocal

logger = logging.getLogger(__name__)
router = APIRouter(tags=["today"])
PROJECT_ROOT = Path(__file__).resolve().parents[3]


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
    plan_id: Optional[int] = None
    plan_date: str
    algorithm_version: str
    context_snapshot: Optional[dict[str, Any]] = None
    items: list[PlanItemDTO]


class GenerateTodayReq(BaseModel):
    overwrite: bool = True
    profile: Optional[dict[str, Any]] = None


class HourlyReminderDTO(BaseModel):
    enabled: bool
    text: str
    interval_minutes: int
    active_start_hour: int
    active_end_hour: int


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
                "plan_id": None,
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
        plan_id=pl.id,
        plan_date=str(pl.plan_date),
        algorithm_version=pl.algorithm_version or "unknown",
        context_snapshot=pl.context_snapshot,
        items=out_items,
        )


@router.post("/api/today/generate", response_model=PlanDTO)
def generate_today(req: Optional[GenerateTodayReq] = None):
    overwrite = bool(req.overwrite) if req is not None else False
    logger.info("generate_today: overwrite=%s", overwrite)
    try:
        generate_today_plan(
            plan_date=date.today(),
            overwrite=overwrite,
            context_snapshot=None,
            profile_settings=req.profile if req is not None else None,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return get_today()


@router.get("/api/hourly-reminder", response_model=HourlyReminderDTO)
def get_hourly_reminder():
    load_dotenv(PROJECT_ROOT / ".env", override=True)
    text = (os.environ.get("SELF_MANAGE_HOURLY_REMINDER_TEXT") or "").strip()
    raw_interval = os.environ.get("SELF_MANAGE_HOURLY_REMINDER_INTERVAL_MINUTES") or "60"
    raw_start_hour = os.environ.get("SELF_MANAGE_HOURLY_REMINDER_START_HOUR") or "0"
    raw_end_hour = os.environ.get("SELF_MANAGE_HOURLY_REMINDER_END_HOUR") or "24"
    try:
        interval_minutes = int(raw_interval)
    except ValueError:
        interval_minutes = 60
    try:
        active_start_hour = int(raw_start_hour)
    except ValueError:
        active_start_hour = 0
    try:
        active_end_hour = int(raw_end_hour)
    except ValueError:
        active_end_hour = 24

    interval_minutes = max(1, interval_minutes)
    active_start_hour = max(0, min(23, active_start_hour))
    active_end_hour = max(active_start_hour + 1, min(24, active_end_hour))
    return HourlyReminderDTO(
        enabled=bool(text),
        text=text,
        interval_minutes=interval_minutes,
        active_start_hour=active_start_hour,
        active_end_hour=active_end_hour,
    )
