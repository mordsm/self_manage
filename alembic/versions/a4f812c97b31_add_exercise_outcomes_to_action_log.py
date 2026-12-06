"""add exercise outcomes to action log

Revision ID: a4f812c97b31
Revises: c58aadd2296d
Create Date: 2026-06-09

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a4f812c97b31"
down_revision: Union[str, Sequence[str], None] = "c58aadd2296d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "action_log", sa.Column("outcome_metric", sa.String(length=200), nullable=True)
    )
    op.add_column(
        "action_log",
        sa.Column("expected_direction", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "action_log", sa.Column("measurement_before", sa.Numeric(), nullable=True)
    )
    op.add_column(
        "action_log", sa.Column("measurement_after", sa.Numeric(), nullable=True)
    )
    op.add_column(
        "action_log",
        sa.Column(
            "safety_issue",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "action_log", sa.Column("safety_feedback", sa.Text(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("action_log", "safety_feedback")
    op.drop_column("action_log", "safety_issue")
    op.drop_column("action_log", "measurement_after")
    op.drop_column("action_log", "measurement_before")
    op.drop_column("action_log", "expected_direction")
    op.drop_column("action_log", "outcome_metric")
