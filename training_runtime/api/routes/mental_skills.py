from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field

from core.db import SessionLocal
from training_runtime.services import mental_skills


def verify_actions_api_key(authorization: str | None = Header(default=None)) -> None:
    expected = os.environ.get("MENTAL_SKILLS_ACTIONS_API_KEY")
    if not expected:
        return
    accepted = {expected, f"Bearer {expected}"}
    if authorization not in accepted:
        raise HTTPException(status_code=401, detail="invalid_actions_api_key")


router = APIRouter(
    prefix="/api/mental-skills",
    tags=["mental-skills"],
    dependencies=[Depends(verify_actions_api_key)],
)


class IdentityResolveRequest(BaseModel):
    display_name: str | None = None
    alias: str | None = None
    local_hint: str | None = None


class SessionStartRequest(BaseModel):
    user_id: int
    skill_id: int
    exercise_id: int | None = None
    mode: str = Field(default="training", pattern="^(training|field)$")
    challenge_intensity: int = Field(default=1, ge=1, le=5)


class EventRequest(BaseModel):
    event_type: str = Field(pattern="^(baseline_response|reflection|micro_skill|retest_response|rating|stop|safety|note)$")
    payload: dict[str, Any] = Field(default_factory=dict)


class CompleteRequest(BaseModel):
    summary: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    next_step: str | None = None


class ObservationRequest(BaseModel):
    user_id: int
    skill_id: int | None = None
    note: str
    payload: dict[str, Any] = Field(default_factory=dict)


class ReflectionRequest(BaseModel):
    user_id: int
    session_id: int | None = None
    skill_id: int | None = None
    text: str


def _not_found(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


@router.post("/identity/resolve")
def resolve_identity(req: IdentityResolveRequest):
    with SessionLocal() as db:
        return mental_skills.resolve_identity(
            db,
            display_name=req.display_name or req.local_hint,
            alias=req.alias,
        )


@router.get("/users")
def list_known_users():
    with SessionLocal() as db:
        return mental_skills.list_users(db)


@router.get("/user/context")
def get_user_context(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            return mental_skills.user_context(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.get("/user/profile")
def get_user_profile(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            context = mental_skills.user_context(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc
        return {
            "user_id": context["user_id"],
            "display_name": context["display_name"],
            "coach_style": context["coach_style"],
        }


@router.get("/skills")
def list_skills():
    with SessionLocal() as db:
        return mental_skills.list_skills(db)


@router.get("/skills/{skill_id}/history")
def get_skill_history(skill_id: int, user_id: int = Query(...), period: str = "6_months"):
    with SessionLocal() as db:
        try:
            context = mental_skills.user_context(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc
        return {
            "user_id": context["user_id"],
            "skill_id": str(skill_id),
            "period": period,
            "history": [
                item for item in context["skill_snapshot"] if item["skill_id"] == str(skill_id)
            ],
        }


@router.get("/training/recommendation")
def get_training_recommendation(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            return mental_skills.recommendation(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.get("/training/session-script")
def get_training_session_script(
    user_id: int = Query(...),
    skill_id: int = Query(...),
    exercise_id: int | None = Query(default=None),
    challenge_intensity: int = Query(default=1, ge=1, le=5),
):
    with SessionLocal() as db:
        try:
            return mental_skills.session_script(
                db,
                user_id=user_id,
                skill_id=skill_id,
                exercise_id=exercise_id,
                challenge_intensity=challenge_intensity,
            )
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.get("/training/next")
def get_next_training_plan(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            return mental_skills.next_training_plan(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.post("/sessions/start")
def start_session(req: SessionStartRequest):
    with SessionLocal() as db:
        try:
            return mental_skills.start_session(
                db,
                user_id=req.user_id,
                skill_id=req.skill_id,
                exercise_id=req.exercise_id,
                mode=req.mode,
                challenge_intensity=req.challenge_intensity,
            )
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.post("/sessions/{session_id}/event")
def add_session_event(session_id: int, req: EventRequest):
    with SessionLocal() as db:
        try:
            return mental_skills.add_session_event(db, session_id, req.event_type, req.payload)
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.post("/sessions/{session_id}/complete")
def complete_session(session_id: int, req: CompleteRequest):
    with SessionLocal() as db:
        try:
            return mental_skills.complete_session(
                db,
                session_id,
                summary=req.summary,
                metrics=req.metrics,
                next_step=req.next_step,
            )
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.post("/observations")
def create_observation(req: ObservationRequest):
    with SessionLocal() as db:
        try:
            return mental_skills.create_observation(
                db,
                req.user_id,
                req.note,
                skill_id=req.skill_id,
                payload=req.payload,
            )
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.get("/patterns")
def get_patterns(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            return mental_skills.patterns(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.post("/reflection")
def create_reflection(req: ReflectionRequest):
    with SessionLocal() as db:
        try:
            return mental_skills.create_reflection(
                db,
                req.user_id,
                req.text,
                session_id=req.session_id,
                skill_id=req.skill_id,
            )
        except ValueError as exc:
            raise _not_found(exc) from exc


@router.get("/progress")
def get_progress(user_id: int = Query(...)):
    with SessionLocal() as db:
        try:
            return mental_skills.progress(db, user_id)
        except ValueError as exc:
            raise _not_found(exc) from exc
