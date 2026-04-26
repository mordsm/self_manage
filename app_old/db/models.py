from __future__ import annotations
from datetime import datetime, date
from sqlalchemy import (
    String, Text, Boolean, Integer, Date, DateTime, ForeignKey,
    Numeric, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base
from sqlalchemy import desc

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

    domain: Mapped["Domain"] = relationship()
    exercise: Mapped["Exercise"] = relationship()
    plan_item: Mapped["PlanItem"] = relationship()
