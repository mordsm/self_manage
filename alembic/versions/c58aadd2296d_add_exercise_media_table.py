"""add exercise_media table

Revision ID: c58aadd2296d
Revises: f4a568100b81
Create Date: 2026-02-17 18:03:46.845925

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c58aadd2296d'
down_revision: Union[str, Sequence[str], None] = 'f4a568100b81'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade():
    op.create_table(
        "exercise_media",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("exercise_id", sa.Integer(), sa.ForeignKey("exercise.id", ondelete="CASCADE"), nullable=False),
        sa.Column("media_type", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("is_local", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    # optional cleanup if you added JSONB column before:
    # op.drop_column("exercise", "media")


def downgrade():
    op.drop_table("exercise_media")
    # optional restore:
    # op.add_column("exercise", sa.Column("media", sa.dialects.postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")))
