from __future__ import annotations
from datetime import datetime, date
from sqlalchemy import (
    String, Text, Boolean, Integer, Date, DateTime, ForeignKey,
    Numeric, UniqueConstraint, JSON
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base
from sqlalchemy import desc

POSTGRES_JSON = JSONB().with_variant(JSON(), "sqlite")

class ContentSource(Base):
    __tablename__ = "content_source"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    type: Mapped[str] = mapped_column(String(30), default="local_json")
    uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    trust_level: Mapped[str] = mapped_column(String(20), default="trusted")
    installed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Domain(Base):
    __tablename__ = "domain"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    label: Mapped[str] = mapped_column(String(120))
    desc: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    exercises: Mapped[list["Exercise"]] = relationship(back_populates="domain")


class Exercise(Base):
    __tablename__ = "exercise"
    __table_args__ = (UniqueConstraint("kind", "slug", name="uq_exercise_kind_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    domain_id: Mapped[int] = mapped_column(ForeignKey("domain.id"))
    slug: Mapped[str] = mapped_column(String(120))
    label: Mapped[str] = mapped_column(String(200))
    minutes_default: Mapped[int] = mapped_column(Integer, default=8)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    how_to: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)
    measurement: Mapped[str | None] = mapped_column(Text, nullable=True)
    common_mistakes: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)

    score_type: Mapped[str] = mapped_column(String(20), default="none")
    score_prompt: Mapped[str | None] = mapped_column(String(200), nullable=True)

    difficulty_level: Mapped[int] = mapped_column(Integer, default=1)
    prereq: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    source_id: Mapped[int | None] = mapped_column(ForeignKey("content_source.id"), nullable=True)

    domain: Mapped["Domain"] = relationship(back_populates="exercises")
    source: Mapped["ContentSource"] = relationship()

    media_items: Mapped[list["ExerciseMedia"]] = relationship(
    back_populates="exercise",
    cascade="all, delete-orphan",
    passive_deletes=True,
    lazy="selectin",                 # ✅ auto selectin loading when Exercise is loaded
    order_by="ExerciseMedia.id",     # ✅ deterministic order (or .created_at if you add it)
)


class ExerciseMedia(Base):
    __tablename__ = "exercise_media"
    id: Mapped[int] = mapped_column(primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercise.id", ondelete="CASCADE"))
    media_type: Mapped[str] = mapped_column(String(20))  # image/video/audio
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    url: Mapped[str] = mapped_column(Text)
    is_local: Mapped[bool] = mapped_column(Boolean, default=False)

    exercise: Mapped["Exercise"] = relationship(back_populates="media_items")


class Plan(Base):
    __tablename__ = "plan"
    id: Mapped[int] = mapped_column(primary_key=True)
    plan_date: Mapped[date] = mapped_column(Date, unique=True)
    algorithm_version: Mapped[str] = mapped_column(String(30), default="v1")
    context_snapshot: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    items: Mapped[list["PlanItem"]] = relationship(back_populates="plan", cascade="all, delete-orphan")

class PlanItem(Base):
    __tablename__ = "plan_item"
    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id"))
    kind: Mapped[str] = mapped_column(String(20))  # cognitive/mental/physical
    domain_id: Mapped[int] = mapped_column(ForeignKey("domain.id"))
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercise.id"))
    minutes_planned: Mapped[int] = mapped_column(Integer, default=8)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    plan: Mapped["Plan"] = relationship(back_populates="items")
    domain: Mapped["Domain"] = relationship()
    exercise: Mapped["Exercise"] = relationship()

class ActionLog(Base):
    __tablename__ = "action_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    kind: Mapped[str] = mapped_column(String(20))  # cognitive/mental/physical
    domain_id: Mapped[int] = mapped_column(ForeignKey("domain.id"))
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercise.id"))
    plan_item_id: Mapped[int | None] = mapped_column(ForeignKey("plan_item.id"), nullable=True)

    minutes: Mapped[int] = mapped_column(Integer, default=0)
    score_value: Mapped[float | None] = mapped_column(Numeric, nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome_metric: Mapped[str | None] = mapped_column(String(200), nullable=True)
    expected_direction: Mapped[str | None] = mapped_column(String(20), nullable=True)
    measurement_before: Mapped[float | None] = mapped_column(Numeric, nullable=True)
    measurement_after: Mapped[float | None] = mapped_column(Numeric, nullable=True)
    safety_issue: Mapped[bool] = mapped_column(Boolean, default=False)
    safety_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)

    domain: Mapped["Domain"] = relationship()
    exercise: Mapped["Exercise"] = relationship()
    plan_item: Mapped["PlanItem"] = relationship()


class MentalUser(Base):
    __tablename__ = "mental_user"
    __table_args__ = (UniqueConstraint("normalized_display_name", name="uq_mental_user_normalized_display_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str] = mapped_column(String(120))
    normalized_display_name: Mapped[str] = mapped_column(String(120))
    aliases: Mapped[list | None] = mapped_column(POSTGRES_JSON, nullable=True)
    auth_subject: Mapped[str | None] = mapped_column(String(240), nullable=True)
    timezone: Mapped[str] = mapped_column(String(80), default="Asia/Jerusalem")
    coach_style: Mapped[str] = mapped_column(String(40), default="curious")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MentalUserIdentityClaim(Base):
    __tablename__ = "mental_user_identity_claim"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    claim_type: Mapped[str] = mapped_column(String(40))
    claim_value: Mapped[str] = mapped_column(String(240))
    confidence: Mapped[int] = mapped_column(Integer, default=1)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["MentalUser"] = relationship()


class MentalSkill(Base):
    __tablename__ = "mental_skill"
    __table_args__ = (UniqueConstraint("code", name="uq_mental_skill_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class MentalSkillExercise(Base):
    __tablename__ = "mental_skill_exercise"
    __table_args__ = (UniqueConstraint("skill_id", "slug", name="uq_mental_skill_exercise_skill_slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("mental_skill.id", ondelete="CASCADE"))
    exercise_id: Mapped[int | None] = mapped_column(ForeignKey("exercise.id"), nullable=True)
    slug: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    challenge_type: Mapped[str] = mapped_column(String(80))
    min_level: Mapped[int] = mapped_column(Integer, default=1)
    max_level: Mapped[int] = mapped_column(Integer, default=2)
    template: Mapped[dict | None] = mapped_column(POSTGRES_JSON, nullable=True)
    safety: Mapped[dict | None] = mapped_column(POSTGRES_JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    skill: Mapped["MentalSkill"] = relationship()
    exercise: Mapped["Exercise"] = relationship()


class MentalMuscleMapEntry(Base):
    __tablename__ = "mental_muscle_map_entry"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_mental_muscle_user_skill"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    skill_id: Mapped[int] = mapped_column(ForeignKey("mental_skill.id", ondelete="CASCADE"))
    current_training_level: Mapped[int] = mapped_column(Integer, default=1)
    confidence: Mapped[int] = mapped_column(Integer, default=1)
    sessions_count: Mapped[int] = mapped_column(Integer, default=0)
    recent_performance: Mapped[dict | None] = mapped_column(POSTGRES_JSON, nullable=True)
    trend: Mapped[str] = mapped_column(String(40), default="insufficient_data")
    last_trained_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    preferred_exercises: Mapped[list | None] = mapped_column(POSTGRES_JSON, nullable=True)
    ineffective_exercises: Mapped[list | None] = mapped_column(POSTGRES_JSON, nullable=True)
    known_triggers: Mapped[list | None] = mapped_column(POSTGRES_JSON, nullable=True)
    effective_regulation_methods: Mapped[list | None] = mapped_column(POSTGRES_JSON, nullable=True)

    user: Mapped["MentalUser"] = relationship()
    skill: Mapped["MentalSkill"] = relationship()


class MentalTrainingSession(Base):
    __tablename__ = "mental_training_session"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    skill_id: Mapped[int] = mapped_column(ForeignKey("mental_skill.id"))
    mental_skill_exercise_id: Mapped[int | None] = mapped_column(ForeignKey("mental_skill_exercise.id"), nullable=True)
    mode: Mapped[str] = mapped_column(String(20), default="training")
    status: Mapped[str] = mapped_column(String(30), default="active")
    challenge_intensity: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["MentalUser"] = relationship()
    skill: Mapped["MentalSkill"] = relationship()
    mental_skill_exercise: Mapped["MentalSkillExercise"] = relationship()


class MentalSessionEvent(Base):
    __tablename__ = "mental_session_event"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("mental_training_session.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(60))
    payload: Mapped[dict] = mapped_column(POSTGRES_JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    session: Mapped["MentalTrainingSession"] = relationship()


class MentalSessionSummary(Base):
    __tablename__ = "mental_session_summary"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("mental_training_session.id", ondelete="CASCADE"), unique=True)
    summary_text: Mapped[str] = mapped_column(Text)
    metrics: Mapped[dict | None] = mapped_column(POSTGRES_JSON, nullable=True)
    next_step: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    session: Mapped["MentalTrainingSession"] = relationship()


class MentalObservation(Base):
    __tablename__ = "mental_observation"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("mental_skill.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(40), default="gpt")
    note: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict | None] = mapped_column(POSTGRES_JSON, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MentalPattern(Base):
    __tablename__ = "mental_pattern"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("mental_skill.id"), nullable=True)
    pattern_type: Mapped[str] = mapped_column(String(80))
    evidence_count: Mapped[int] = mapped_column(Integer, default=1)
    summary: Mapped[str] = mapped_column(Text)
    confidence: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MentalReflection(Base):
    __tablename__ = "mental_reflection"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("mental_user.id", ondelete="CASCADE"))
    session_id: Mapped[int | None] = mapped_column(ForeignKey("mental_training_session.id"), nullable=True)
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("mental_skill.id"), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
