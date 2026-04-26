# app/db/repo/plans_repo.py
from datetime import date
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app_old.db.models import Plan, PlanItem, ActionLog

def get_plan_for_date(db: Session, plan_date: date) -> Plan | None:
    return db.scalar(select(Plan).where(Plan.plan_date == plan_date))

def get_plan_items(db: Session, plan_id: int) -> list[PlanItem]:
    return db.scalars(
        select(PlanItem).where(PlanItem.plan_id == plan_id).order_by(PlanItem.order_index.asc())
    ).all()

def get_last_log_for_plan_item(db: Session, plan_item_id: int) -> ActionLog | None:
    return db.scalar(
        select(ActionLog)
        .where(ActionLog.plan_item_id == plan_item_id)
        .order_by(desc(ActionLog.ts))
        .limit(1)
    )