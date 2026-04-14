"""add daily volume estimate to market order summaries

Revision ID: 20260414_02
Revises: 20260414_01
Create Date: 2026-04-14 00:30:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260414_02"
down_revision = "20260414_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "market_orders_summary",
        sa.Column("daily_volume_estimate", sa.Numeric(precision=20, scale=2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("market_orders_summary", "daily_volume_estimate")