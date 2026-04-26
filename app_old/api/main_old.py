from __future__ import annotations
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
import sys
from pathlib import Path
from datetime import date, datetime, timezone
from typing import Optional, Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from db.engine import SessionLocal
from db.models import Domain, Exercise


#ROOT = Path(__file__).resolve().parents[1]  # C:\workspace\self_manage
#sys.path.insert(0, str(ROOT))

from sqlalchemy import select, desc
from db.engine import SessionLocal
from db.models import Plan, PlanItem, ActionLog, Domain, Exercise

# אם יש לך את זה כבר:
# from ppts.db_repo import create_or_get_today_plan_db
from self_manage.app_old.services.plan_generator import create_or_get_today_plan_db  # אם זה לא עובד אצלך, תשנה ל-import שמתאים למבנה שלך


app = FastAPI(title="Self Manage API")

app.mount("/static", StaticFiles(directory="static"), name="static")






class ExerciseCreate(BaseModel):
    kind: str = Field(pattern="^(cognitive|physical|mental)$")
    domain_slug: str
    slug: str
    label: str
    minutes_default: int = 5
    difficulty: int = 1
    notes: str | None = None
    how_to: list[str] = []
    measurement: str | None = None
    common_mistakes: list[str] = []
    tags: list[str] = []

@app.get("/api/domains")
def list_domains():
    with SessionLocal() as db:
        rows = db.scalars(select(Domain).where(Domain.is_active == True)).all() if hasattr(Domain, "is_active") else db.scalars(select(Domain)).all()
        return [{"id": d.id, "kind": d.kind, "slug": d.slug, "label": getattr(d, "label", d.slug)} for d in rows]

@app.post("/api/exercises")
def create_exercise(payload: ExerciseCreate):
    with SessionLocal() as db:
        dom = db.scalar(select(Domain).where(Domain.kind == payload.kind, Domain.slug == payload.domain_slug))
        if not dom:
            raise HTTPException(status_code=400, detail=f"Domain not found: kind={payload.kind} slug={payload.domain_slug}")

        exists = db.scalar(select(Exercise).where(Exercise.kind == payload.kind, Exercise.slug == payload.slug))
        if exists:
            raise HTTPException(status_code=409, detail="Exercise slug already exists for this kind")

        ex = Exercise(kind=payload.kind, slug=payload.slug, domain_id=dom.id)
        if hasattr(ex, "label"): ex.label = payload.label
        if hasattr(ex, "minutes_default"): ex.minutes_default = payload.minutes_default
        if hasattr(ex, "difficulty"): ex.difficulty = payload.difficulty
        if hasattr(ex, "notes"): ex.notes = payload.notes
        if hasattr(ex, "measurement"): ex.measurement = payload.measurement
        if hasattr(ex, "how_to"): ex.how_to = payload.how_to
        if hasattr(ex, "common_mistakes"): ex.common_mistakes = payload.common_mistakes
        if hasattr(ex, "tags"): ex.tags = payload.tags
        if hasattr(ex, "is_active"): ex.is_active = True

        db.add(ex)
        db.commit()
        db.refresh(ex)
        return {"id": ex.id, "kind": ex.kind, "slug": ex.slug}

@app.get("/")
def home():
    return RedirectResponse(url="/static/index.html")

# ---------- DTOs ----------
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
    plan_date: str
    algorithm_version: str
    context_snapshot: Optional[dict[str, Any]] = None
    items: list[PlanItemDTO]


class GenerateTodayReq(BaseModel):
    overwrite: bool = True


class LogCreateDTO(BaseModel):
    completed: bool = False
    minutes: int
    score_value: Optional[float] = None
    notes: Optional[str] = None
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None


def _status_from_last_log(last: Optional[ActionLog]) -> str:
    if not last:
        return "pending"
    if last.completed:
        return "completed"
    return "partial"


def _exercise_to_dto(ex: Exercise) -> ExerciseDTO:
    return ExerciseDTO(
        slug=ex.slug,
        label=ex.label or ex.slug,
        minutes_default=int(ex.minutes_default or 0),
        notes=ex.notes,
        how_to=ex.how_to if isinstance(ex.how_to, list) else None,
        measurement=ex.measurement,
        common_mistakes=ex.common_mistakes if isinstance(ex.common_mistakes, list) else None,
        score=ScoreSchemaDTO(type=getattr(ex, "score_type", None) or "none", prompt=getattr(ex, "score_prompt", None)),
        media=[],  # שלב 1: ריק. בהמשך נקשר לטבלת media
    )


# ---------- API ----------
@app.get("/api/today", response_model=PlanDTO)
def get_today():
    with SessionLocal() as db:
        pl = db.scalar(select(Plan).where(Plan.plan_date == date.today()))
        if not pl:
            raise HTTPException(status_code=404, detail="no_plan_for_today")

        items = db.scalars(
            select(PlanItem).where(PlanItem.plan_id == pl.id).order_by(PlanItem.order_index.asc())
        ).all()

        out_items: list[PlanItemDTO] = []
        for it in items:
            ex = it.exercise
            dom = it.domain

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
                    domain=DomainDTO(slug=dom.slug, label=dom.label or dom.slug),
                    exercise=_exercise_to_dto(ex),
                    status=_status_from_last_log(last_log),
                )
            )

        return PlanDTO(
            plan_date=str(pl.plan_date),
            algorithm_version=pl.algorithm_version or "unknown",
            context_snapshot=pl.context_snapshot,
            items=out_items,
        )



@app.post("/api/today/generate", response_model=PlanDTO)
def generate_today(req: GenerateTodayReq):
    # בשלב 1: ייצור plan מה-DB (האלגוריתם שלך)
    pl = create_or_get_today_plan_db(
        plan_date=date.today(),
        overwrite=req.overwrite,
        context_snapshot=None,
    )
    # נחזיר את אותו מבנה כמו get_today
    return get_today()


@app.get("/api/session/{plan_item_id}")
def get_session(plan_item_id: int):
    with SessionLocal() as db:
        it = db.scalar(select(PlanItem).where(PlanItem.id == plan_item_id))
        if not it:
            raise HTTPException(status_code=404, detail="plan_item_not_found")

        pl = db.scalar(select(Plan).where(Plan.id == it.plan_id))
        ex = it.exercise
        dom = it.domain

        last_log = db.scalar(
            select(ActionLog)
            .where(ActionLog.plan_item_id == it.id)
            .order_by(desc(ActionLog.ts))
            .limit(1)
        )

        return {
            "plan_item_id": it.id,
            "plan_date": str(pl.plan_date),
            "order": int(it.order_index),
            "kind": it.kind,
            "domain": {"slug": dom.slug, "label": dom.label or dom.slug},
            "exercise": _exercise_to_dto(ex).model_dump(),
            "status": _status_from_last_log(last_log),
            "last_log": None if not last_log else {
                "action_log_id": last_log.id,
                "completed": bool(last_log.completed),
                "minutes": int(last_log.minutes or 0),
                "score_value": last_log.score_value,
                "notes": last_log.notes,
            }
        }


@app.post("/api/session/{plan_item_id}/log")
def post_log(plan_item_id: int, req: LogCreateDTO):
    with SessionLocal() as db:
        it = db.scalar(select(PlanItem).where(PlanItem.id == plan_item_id))
        if not it:
            raise HTTPException(status_code=404, detail="plan_item_not_found")

        now = datetime.now(timezone.utc)
        db.add(
            ActionLog(
                ts=now,
                kind=it.kind,
                domain_id=it.domain_id,
                exercise_id=it.exercise_id,
                plan_item_id=it.id,
                minutes=int(req.minutes),
                score_value=req.score_value,
                completed=bool(req.completed),
                notes=req.notes,
                started_at=req.started_at,
                ended_at=req.ended_at,
            )
        )
        db.commit()
        return {"ok": True}
