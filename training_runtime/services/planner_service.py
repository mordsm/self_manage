# app/services/planner_service.py
from datetime import date
from app_old.db.models import Plan
from app_old.services.plan_generator import create_or_get_today_plan_db
from training_runtime.services.user_profile import load_profile_settings, normalize_profile

def generate_today_plan(*, plan_date: date, overwrite: bool, context_snapshot=None, profile_settings=None) -> Plan:
    profile = normalize_profile(profile_settings) if profile_settings is not None else load_profile_settings()
    snapshot = dict(context_snapshot or {})
    snapshot["profile"] = profile.to_dict()

    return create_or_get_today_plan_db(
        plan_date=plan_date,
        overwrite=overwrite,
        context_snapshot=snapshot,
        max_difficulty=profile.difficulty_level,
        excluded_kinds=profile.excluded_kinds,
        excluded_domains=profile.excluded_domains,
        required_measurement_terms=profile.required_measurement_terms,
    )
