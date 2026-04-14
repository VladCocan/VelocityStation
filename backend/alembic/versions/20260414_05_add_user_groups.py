"""add user groups

Revision ID: 20260414_05
Revises: 20260414_04
Create Date: 2026-04-14 16:40:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260414_05"
down_revision = "20260414_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("group_names", sa.Text(), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("users", "group_names")