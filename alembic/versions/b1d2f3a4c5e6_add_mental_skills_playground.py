"""add mental skills playground

Revision ID: b1d2f3a4c5e6
Revises: a4f812c97b31
Create Date: 2026-09-04

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b1d2f3a4c5e6"
down_revision: Union[str, Sequence[str], None] = "a4f812c97b31"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "mental_user",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("normalized_display_name", sa.String(length=120), nullable=False),
        sa.Column("aliases", postgresql.JSONB(), nullable=True),
        sa.Column("auth_subject", sa.String(length=240), nullable=True),
        sa.Column("timezone", sa.String(length=80), nullable=False, server_default="Asia/Jerusalem"),
        sa.Column("coach_style", sa.String(length=40), nullable=False, server_default="curious"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("normalized_display_name", name="uq_mental_user_normalized_display_name"),
    )
    op.create_table(
        "mental_skill",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("code", name="uq_mental_skill_code"),
    )
    op.create_table(
        "mental_user_identity_claim",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("claim_type", sa.String(length=40), nullable=False),
        sa.Column("claim_value", sa.String(length=240), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_seen_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "mental_skill_exercise",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercise.id"), nullable=True),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("challenge_type", sa.String(length=80), nullable=False),
        sa.Column("min_level", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_level", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("template", postgresql.JSONB(), nullable=True),
        sa.Column("safety", postgresql.JSONB(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("skill_id", "slug", name="uq_mental_skill_exercise_skill_slug"),
    )
    op.create_table(
        "mental_muscle_map_entry",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id", ondelete="CASCADE"), nullable=False),
        sa.Column("current_training_level", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("confidence", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("sessions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("recent_performance", postgresql.JSONB(), nullable=True),
        sa.Column("trend", sa.String(length=40), nullable=False, server_default="insufficient_data"),
        sa.Column("last_trained_at", sa.DateTime(), nullable=True),
        sa.Column("preferred_exercises", postgresql.JSONB(), nullable=True),
        sa.Column("ineffective_exercises", postgresql.JSONB(), nullable=True),
        sa.Column("known_triggers", postgresql.JSONB(), nullable=True),
        sa.Column("effective_regulation_methods", postgresql.JSONB(), nullable=True),
        sa.UniqueConstraint("user_id", "skill_id", name="uq_mental_muscle_user_skill"),
    )
    op.create_table(
        "mental_training_session",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id"), nullable=False),
        sa.Column("mental_skill_exercise_id", sa.Integer(), sa.ForeignKey("mental_skill_exercise.id"), nullable=True),
        sa.Column("mode", sa.String(length=20), nullable=False, server_default="training"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("challenge_intensity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("started_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("stopped_at", sa.DateTime(), nullable=True),
    )
    op.create_table(
        "mental_session_event",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("mental_training_session.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "mental_session_summary",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("mental_training_session.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(), nullable=True),
        sa.Column("next_step", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "mental_observation",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id"), nullable=True),
        sa.Column("source", sa.String(length=40), nullable=False, server_default="gpt"),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=True),
        sa.Column("observed_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "mental_pattern",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id"), nullable=True),
        sa.Column("pattern_type", sa.String(length=80), nullable=False),
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "mental_reflection",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("mental_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("mental_training_session.id"), nullable=True),
        sa.Column("skill_id", sa.Integer(), sa.ForeignKey("mental_skill.id"), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("mental_reflection")
    op.drop_table("mental_pattern")
    op.drop_table("mental_observation")
    op.drop_table("mental_session_summary")
    op.drop_table("mental_session_event")
    op.drop_table("mental_training_session")
    op.drop_table("mental_muscle_map_entry")
    op.drop_table("mental_skill_exercise")
    op.drop_table("mental_user_identity_claim")
    op.drop_table("mental_skill")
    op.drop_table("mental_user")
