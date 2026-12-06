# app/db/repo/logs_repo.py
from datetime import datetime
from sqlalchemy.orm import Session

from app_old.db.models import ActionLog

def create_action_log(
    db: Session,
    *,
    ts: datetime,
    kind: str,
    domain_id: int,
    exercise_id: int,
    plan_item_id: int | None,
    minutes: int,
    score_value: float | None,
    completed: bool,
    notes: str | None,
    started_at: datetime | None,
    ended_at: datetime | None,
    outcome_metric: str | None = None,
    expected_direction: str | None = None,
    measurement_before: float | None = None,
    measurement_after: float | None = None,
    safety_issue: bool = False,
    safety_feedback: str | None = None,
) -> ActionLog:
    row = ActionLog(
        ts=ts,
        kind=kind,
        domain_id=domain_id,
        exercise_id=exercise_id,
        plan_item_id=plan_item_id,
        minutes=minutes,
        score_value=score_value,
        completed=completed,
        notes=notes,
        started_at=started_at,
        ended_at=ended_at,
        outcome_metric=outcome_metric,
        expected_direction=expected_direction,
        measurement_before=measurement_before,
        measurement_after=measurement_after,
        safety_issue=safety_issue,
        safety_feedback=safety_feedback,
    )
    db.add(row)
    db.flush()
    return row
