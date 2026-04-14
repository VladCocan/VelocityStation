"""add watchlists saved filters and alerts

Revision ID: 20260414_03
Revises: 20260414_02
Create Date: 2026-04-14 12:15:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260414_03"
down_revision = "20260414_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "watchlists",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("scope_type", sa.String(length=50), nullable=False, server_default="default"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_watchlists_name", "watchlists", ["name"])

    op.create_table(
        "saved_filters",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("scope_type", sa.String(length=50), nullable=False, server_default="default"),
        sa.Column("filter_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_saved_filters_name", "saved_filters", ["name"])

    op.create_table(
        "alert_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("scope_type", sa.String(length=50), nullable=False, server_default="default"),
        sa.Column("rule_json", sa.JSON(), nullable=False),
        sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alert_rules_name", "alert_rules", ["name"])

    op.create_table(
        "watchlist_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("watchlist_id", sa.Integer(), nullable=False),
        sa.Column("item_type_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["watchlist_id"], ["watchlists.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("watchlist_id", "item_type_id", name="uq_watchlist_item_watchlist_item"),
    )
    op.create_index("ix_watchlist_items_watchlist_id", "watchlist_items", ["watchlist_id"])
    op.create_index("ix_watchlist_items_item_type_id", "watchlist_items", ["item_type_id"])

    op.create_table(
        "generated_alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("alert_rule_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=True),
        sa.Column("item_type_id", sa.Integer(), nullable=False),
        sa.Column("source_region_id", sa.Integer(), nullable=True),
        sa.Column("target_region_id", sa.Integer(), nullable=True),
        sa.Column("scope_type", sa.String(length=50), nullable=False, server_default="default"),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("dedupe_key", sa.String(length=128), nullable=False),
        sa.Column("triggered_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(["alert_rule_id"], ["alert_rules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["market_snapshots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_region_id"], ["regions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["target_region_id"], ["regions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key"),
    )
    op.create_index("ix_generated_alerts_alert_rule_id", "generated_alerts", ["alert_rule_id"])
    op.create_index("ix_generated_alerts_snapshot_id", "generated_alerts", ["snapshot_id"])
    op.create_index("ix_generated_alerts_item_type_id", "generated_alerts", ["item_type_id"])
    op.create_index("ix_generated_alerts_source_region_id", "generated_alerts", ["source_region_id"])
    op.create_index("ix_generated_alerts_target_region_id", "generated_alerts", ["target_region_id"])
    op.create_index("ix_generated_alerts_dedupe_key", "generated_alerts", ["dedupe_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_generated_alerts_dedupe_key", table_name="generated_alerts")
    op.drop_index("ix_generated_alerts_target_region_id", table_name="generated_alerts")
    op.drop_index("ix_generated_alerts_source_region_id", table_name="generated_alerts")
    op.drop_index("ix_generated_alerts_item_type_id", table_name="generated_alerts")
    op.drop_index("ix_generated_alerts_snapshot_id", table_name="generated_alerts")
    op.drop_index("ix_generated_alerts_alert_rule_id", table_name="generated_alerts")
    op.drop_table("generated_alerts")
    op.drop_index("ix_watchlist_items_item_type_id", table_name="watchlist_items")
    op.drop_index("ix_watchlist_items_watchlist_id", table_name="watchlist_items")
    op.drop_table("watchlist_items")
    op.drop_index("ix_alert_rules_name", table_name="alert_rules")
    op.drop_table("alert_rules")
    op.drop_index("ix_saved_filters_name", table_name="saved_filters")
    op.drop_table("saved_filters")
    op.drop_index("ix_watchlists_name", table_name="watchlists")
    op.drop_table("watchlists")