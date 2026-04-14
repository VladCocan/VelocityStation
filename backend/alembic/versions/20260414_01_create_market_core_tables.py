"""create market core tables

Revision ID: 20260414_01
Revises:
Create Date: 2026-04-14 00:00:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20260414_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "regions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("eve_region_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_regions_eve_region_id"), "regions", ["eve_region_id"], unique=True)

    op.create_table(
        "item_types",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("eve_type_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("group_name", sa.String(length=255), nullable=True),
        sa.Column("category_name", sa.String(length=255), nullable=True),
        sa.Column("volume_m3", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("packaged_volume_m3", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_item_types_eve_type_id"), "item_types", ["eve_type_id"], unique=True)
    op.create_index(op.f("ix_item_types_name"), "item_types", ["name"], unique=False)

    op.create_table(
        "market_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("region_id", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=50), server_default="mock", nullable=False),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["region_id"], ["regions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_market_snapshots_region_id"), "market_snapshots", ["region_id"], unique=False)
    op.create_index(op.f("ix_market_snapshots_snapshot_at"), "market_snapshots", ["snapshot_at"], unique=False)

    op.create_table(
        "stations_or_hubs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("eve_location_id", sa.BigInteger(), nullable=False),
        sa.Column("region_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("system_name", sa.String(length=255), nullable=False),
        sa.Column("station_type", sa.String(length=50), nullable=True),
        sa.Column("is_trade_hub", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["region_id"], ["regions.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_stations_or_hubs_eve_location_id"), "stations_or_hubs", ["eve_location_id"], unique=True)
    op.create_index(op.f("ix_stations_or_hubs_name"), "stations_or_hubs", ["name"], unique=False)
    op.create_index(op.f("ix_stations_or_hubs_region_id"), "stations_or_hubs", ["region_id"], unique=False)

    op.create_table(
        "market_orders_summary",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=False),
        sa.Column("item_type_id", sa.Integer(), nullable=False),
        sa.Column("station_or_hub_id", sa.Integer(), nullable=False),
        sa.Column("buy_price_max", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("sell_price_min", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("buy_volume", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("sell_volume", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("spread_absolute", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("spread_percent", sa.Numeric(precision=10, scale=4), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["market_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["station_or_hub_id"], ["stations_or_hubs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "snapshot_id",
            "item_type_id",
            "station_or_hub_id",
            name="uq_market_orders_summary_snapshot_item_station",
        ),
    )
    op.create_index(op.f("ix_market_orders_summary_item_type_id"), "market_orders_summary", ["item_type_id"], unique=False)
    op.create_index(op.f("ix_market_orders_summary_snapshot_id"), "market_orders_summary", ["snapshot_id"], unique=False)
    op.create_index(
        op.f("ix_market_orders_summary_station_or_hub_id"),
        "market_orders_summary",
        ["station_or_hub_id"],
        unique=False,
    )

    op.create_table(
        "trade_opportunities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=False),
        sa.Column("item_type_id", sa.Integer(), nullable=False),
        sa.Column("source_station_id", sa.Integer(), nullable=False),
        sa.Column("destination_station_id", sa.Integer(), nullable=False),
        sa.Column("buy_price", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("sell_price", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("gross_margin", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("margin_percent", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("estimated_profit", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("available_volume", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["destination_station_id"], ["stations_or_hubs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["market_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_station_id"], ["stations_or_hubs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_trade_opportunities_destination_station_id"), "trade_opportunities", ["destination_station_id"], unique=False)
    op.create_index(op.f("ix_trade_opportunities_estimated_profit"), "trade_opportunities", ["estimated_profit"], unique=False)
    op.create_index(op.f("ix_trade_opportunities_item_type_id"), "trade_opportunities", ["item_type_id"], unique=False)
    op.create_index(op.f("ix_trade_opportunities_snapshot_id"), "trade_opportunities", ["snapshot_id"], unique=False)
    op.create_index(op.f("ix_trade_opportunities_source_station_id"), "trade_opportunities", ["source_station_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_trade_opportunities_source_station_id"), table_name="trade_opportunities")
    op.drop_index(op.f("ix_trade_opportunities_snapshot_id"), table_name="trade_opportunities")
    op.drop_index(op.f("ix_trade_opportunities_item_type_id"), table_name="trade_opportunities")
    op.drop_index(op.f("ix_trade_opportunities_estimated_profit"), table_name="trade_opportunities")
    op.drop_index(op.f("ix_trade_opportunities_destination_station_id"), table_name="trade_opportunities")
    op.drop_table("trade_opportunities")

    op.drop_index(
        op.f("ix_market_orders_summary_station_or_hub_id"),
        table_name="market_orders_summary",
    )
    op.drop_index(op.f("ix_market_orders_summary_snapshot_id"), table_name="market_orders_summary")
    op.drop_index(op.f("ix_market_orders_summary_item_type_id"), table_name="market_orders_summary")
    op.drop_table("market_orders_summary")

    op.drop_index(op.f("ix_stations_or_hubs_region_id"), table_name="stations_or_hubs")
    op.drop_index(op.f("ix_stations_or_hubs_name"), table_name="stations_or_hubs")
    op.drop_index(op.f("ix_stations_or_hubs_eve_location_id"), table_name="stations_or_hubs")
    op.drop_table("stations_or_hubs")

    op.drop_index(op.f("ix_market_snapshots_snapshot_at"), table_name="market_snapshots")
    op.drop_index(op.f("ix_market_snapshots_region_id"), table_name="market_snapshots")
    op.drop_table("market_snapshots")

    op.drop_index(op.f("ix_item_types_name"), table_name="item_types")
    op.drop_index(op.f("ix_item_types_eve_type_id"), table_name="item_types")
    op.drop_table("item_types")

    op.drop_index(op.f("ix_regions_eve_region_id"), table_name="regions")
    op.drop_table("regions")