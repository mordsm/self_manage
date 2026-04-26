# app/services/planner_service.py
from datetime import date
from app_old.db.models import Plan
from app_old.services.plan_generator import create_or_get_today_plan_db

def generate_today_plan(*, plan_date: date, overwrite: bool, context_snapshot=None) -> Plan:
    return create_or_get_today_plan_db(
        plan_date=plan_date,
        overwrite=overwrite,
        context_snapshot=context_snapshot,
    )