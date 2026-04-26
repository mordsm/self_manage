# app/db/repo/exercises_repo.py
from sqlalchemy.orm import Session
from sqlalchemy import select

from app_old.db.models import Exercise

def get_exercise(db: Session, exercise_id: int) -> Exercise | None:
    return db.get(Exercise, exercise_id)

def update_exercise_fields(db: Session, ex: Exercise, fields: dict) -> None:
    for k, v in fields.items():
        setattr(ex, k, v)
    db.flush()