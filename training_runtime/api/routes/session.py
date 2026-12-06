# app/api/routes/session.py
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional
import logging
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload

from app_old.db.engine import SessionLocal
from app_old.db.models import Plan, PlanItem, ActionLog, Exercise
from app_old.db.repo.logs_repo import create_action_log
from training_runtime.services.forge_connector import submit_exercise_to_forge

logger = logging.getLogger(__name__)
router = APIRouter(tags=["session"])


class LogCreateDTO(BaseModel):
    completed: bool = False
    minutes: int
    score_value: Optional[float] = None
    notes: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    outcome_metric: Optional[str] = None
    expected_direction: Optional[Literal["increase", "decrease"]] = None
    measurement_before: Optional[float] = None
    measurement_after: Optional[float] = None
    safety_issue: bool = False
    safety_feedback: Optional[str] = None


def _status_from_last_log(last: Optional[ActionLog]) -> str:
    if not last:
        return "pending"
    if last.completed:
        return "completed"
    return "partial"


def _ensure_tz(dt: Optional[datetime]) -> Optional[datetime]:
    if not dt:
        return None
    # if client sends naive datetime -> treat as UTC
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _exercise_i18n(ex: Exercise) -> dict:
    prereq = ex.prereq if isinstance(ex.prereq, dict) else {}
    i18n = prereq.get("i18n")
    return i18n if isinstance(i18n, dict) else {}


def _validate_log_request(req: LogCreateDTO) -> None:
    has_before = req.measurement_before is not None
    has_after = req.measurement_after is not None
    if has_before != has_after:
        raise HTTPException(
            status_code=422,
            detail="measurement_before_and_after_must_be_provided_together",
        )
    if has_before and not (req.outcome_metric or "").strip():
        raise HTTPException(
            status_code=422,
            detail="outcome_metric_required_for_measurements",
        )
    if has_before and req.expected_direction is None:
        raise HTTPException(
            status_code=422,
            detail="expected_direction_required_for_measurements",
        )
    if req.safety_issue and not (req.safety_feedback or "").strip():
        raise HTTPException(
            status_code=422,
            detail="safety_feedback_required_when_issue_reported",
        )


def _forge_exercise_payload(it: PlanItem, req: LogCreateDTO) -> dict:
    exercise = it.exercise
    domain = getattr(it, "domain", None)
    outcome_metric = (
        (req.outcome_metric or "").strip()
        or (exercise.score_prompt or "").strip()
        or (exercise.measurement or "").strip()
        or "unspecified_outcome"
    )
    return {
        "exercise": {
            "exercise_id": exercise.id,
            "slug": exercise.slug,
            "label": exercise.label or exercise.slug,
            "kind": it.kind,
            "domain": getattr(domain, "slug", None) or str(it.domain_id),
            "minutes_planned": max(1, int(it.minutes_planned or exercise.minutes_default or 1)),
            "measurement": exercise.measurement or "",
            "target_metric": outcome_metric,
            "expected_direction": req.expected_direction or "increase",
            "safety_notes": exercise.notes or "",
        },
        "session": {
            "completed": bool(req.completed),
            "minutes": int(req.minutes),
            "score_value": req.score_value,
            "notes": req.notes or "",
        },
        "outcome": {
            "before_value": req.measurement_before,
            "after_value": req.measurement_after,
            "follow_up_value": None,
            "safety_issue": req.safety_feedback if req.safety_issue else "",
            "user_feedback": req.notes or "",
        },
    }


@router.get("/api/session/{plan_item_id}")
def get_session(plan_item_id: int):
    logger.info("get_session")
    with SessionLocal() as db:
        it = db.scalar(
                select(PlanItem)
                .where(PlanItem.id == plan_item_id)
                .options(
                   selectinload(PlanItem.domain),
                   selectinload(PlanItem.exercise).selectinload(Exercise.media_items),
                )
            )
        if not it:
            raise HTTPException(status_code=404, detail="plan_item_not_found")
        logger.info("before db.scalar")
        pl = db.scalar(select(Plan).where(Plan.id == it.plan_id))
        if not pl:
            raise HTTPException(status_code=500, detail="plan_not_found_for_plan_item")

        last_log = db.scalar(
            select(ActionLog)
            .where(ActionLog.plan_item_id == it.id)
            .order_by(desc(ActionLog.ts))
            .limit(1)
        )

        plan_item_payload = {
            "plan_item_id": it.id,
            "plan_date": str(pl.plan_date),
            "order": int(it.order_index or 0),
            "kind": it.kind,
            "domain": {
                "slug": getattr(it.domain, "slug", None),
                "label": getattr(it.domain, "label", None) or getattr(it.domain, "slug", None),
            },
            "exercise": {
                "id": it.exercise.id,
                "slug": it.exercise.slug,
                "label": it.exercise.label or it.exercise.slug,
                "minutes_default": int(it.exercise.minutes_default or 0),
                "notes": it.exercise.notes,
                "how_to": it.exercise.how_to if isinstance(it.exercise.how_to, list) else [],
                "measurement": it.exercise.measurement,
                "common_mistakes": it.exercise.common_mistakes if isinstance(it.exercise.common_mistakes, list) else [],
                "i18n": _exercise_i18n(it.exercise),
                "score": {
                    "type": getattr(it.exercise, "score_type", None) or "none",
                    "prompt": getattr(it.exercise, "score_prompt", None),
                },
               "media": [
                    {
                        "id": m.id,
                        "type": m.media_type,
                        "title": m.title,
                        "url": m.url,
                        "is_local": m.is_local,
                    }
                    for m in (it.exercise.media_items or [])
                ],

            },
        }

        return {
            "plan_item": plan_item_payload,          # ✅ stable envelope
            "status": _status_from_last_log(last_log),
            "last_log": None if not last_log else {
                "action_log_id": last_log.id,
                "completed": bool(last_log.completed),
                "minutes": int(last_log.minutes or 0),
                "score_value": float(last_log.score_value) if last_log.score_value is not None else None,
                "notes": last_log.notes,
                "started_at": last_log.started_at.isoformat() if last_log.started_at else None,
                "ended_at": last_log.ended_at.isoformat() if last_log.ended_at else None,
                "outcome_metric": last_log.outcome_metric,
                "expected_direction": last_log.expected_direction,
                "measurement_before": (
                    float(last_log.measurement_before)
                    if last_log.measurement_before is not None
                    else None
                ),
                "measurement_after": (
                    float(last_log.measurement_after)
                    if last_log.measurement_after is not None
                    else None
                ),
                "safety_issue": bool(last_log.safety_issue),
                "safety_feedback": last_log.safety_feedback,
            }
        }


@router.post("/api/session/{plan_item_id}/log")
def post_log(plan_item_id: int, req: LogCreateDTO, background_tasks: BackgroundTasks):
    _validate_log_request(req)

    with SessionLocal() as db:
        it = db.scalar(
            select(PlanItem)
            .options(
                selectinload(PlanItem.domain),
                selectinload(PlanItem.exercise).selectinload(Exercise.media_items)
            )
            .where(PlanItem.id == plan_item_id)
        )

        if not it:
            raise HTTPException(status_code=404, detail="plan_item_not_found")

        now = datetime.now(timezone.utc)

        log = create_action_log(
            db,
            ts=now,
            kind=it.kind,
            domain_id=it.domain_id,
            exercise_id=it.exercise_id,
            plan_item_id=it.id,
            minutes=int(req.minutes),
            score_value=req.score_value,
            completed=bool(req.completed),
            notes=req.notes,
            started_at=_ensure_tz(req.started_at),
            ended_at=_ensure_tz(req.ended_at),
            outcome_metric=req.outcome_metric,
            expected_direction=req.expected_direction,
            measurement_before=req.measurement_before,
            measurement_after=req.measurement_after,
            safety_issue=req.safety_issue,
            safety_feedback=req.safety_feedback,
        )
        db.commit()
        payload = _forge_exercise_payload(it, req)
        action_log_id = getattr(log, "id", None)
        background_tasks.add_task(
            submit_exercise_to_forge,
            f"action-log:{action_log_id}",
            payload,
        )

        return {
            "ok": True,
            "action_log_id": action_log_id,
            "forge": "scheduled",
        }
