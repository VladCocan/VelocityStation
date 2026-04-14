"""add product foundations

Revision ID: 20260414_04
Revises: 20260414_03
Create Date: 2026-04-14 13:20:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260414_04"
down_revision = "20260414_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=512), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "onboarding_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("session_token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_token_hash"),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_session_token_hash", "user_sessions", ["session_token_hash"], unique=True)
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])

    for table_name in ["watchlists", "saved_filters", "alert_rules", "generated_alerts"]:
        op.add_column(table_name, sa.Column("owner_user_id", sa.Integer(), nullable=True))
        op.create_index(f"ix_{table_name}_owner_user_id", table_name, ["owner_user_id"])
        op.create_foreign_key(
            f"fk_{table_name}_owner_user_id_users",
            table_name,
            "users",
            ["owner_user_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_table(
        "linked_eve_characters",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("character_id", sa.BigInteger(), nullable=False),
        sa.Column("character_name", sa.String(length=255), nullable=False),
        sa.Column("corporation_name", sa.String(length=255), nullable=True),
        sa.Column("scopes", sa.Text(), nullable=False),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("access_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )
    op.create_index("ix_linked_eve_characters_user_id", "linked_eve_characters", ["user_id"])
    op.create_index("ix_linked_eve_characters_character_id", "linked_eve_characters", ["character_id"], unique=True)
    op.create_index("ix_linked_eve_characters_character_name", "linked_eve_characters", ["character_name"])

    op.create_table(
        "character_wallet_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("linked_character_id", sa.Integer(), nullable=False),
        sa.Column("wallet_balance", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["linked_character_id"], ["linked_eve_characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_character_wallet_snapshots_linked_character_id", "character_wallet_snapshots", ["linked_character_id"])

    op.create_table(
        "character_market_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("linked_character_id", sa.Integer(), nullable=False),
        sa.Column("eve_order_id", sa.BigInteger(), nullable=False),
        sa.Column("item_type_id", sa.Integer(), nullable=True),
        sa.Column("location_name", sa.String(length=255), nullable=False),
        sa.Column("order_type", sa.String(length=20), nullable=False),
        sa.Column("price", sa.Numeric(precision=20, scale=2), nullable=False),
        sa.Column("volume_total", sa.BigInteger(), nullable=False),
        sa.Column("volume_remain", sa.BigInteger(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["linked_character_id"], ["linked_eve_characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("eve_order_id"),
    )
    op.create_index("ix_character_market_orders_linked_character_id", "character_market_orders", ["linked_character_id"])
    op.create_index("ix_character_market_orders_eve_order_id", "character_market_orders", ["eve_order_id"], unique=True)

    op.create_table(
        "character_assets",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("linked_character_id", sa.Integer(), nullable=False),
        sa.Column("eve_item_id", sa.BigInteger(), nullable=False),
        sa.Column("item_type_id", sa.Integer(), nullable=True),
        sa.Column("item_name", sa.String(length=255), nullable=False),
        sa.Column("location_name", sa.String(length=255), nullable=True),
        sa.Column("quantity", sa.BigInteger(), nullable=False),
        sa.Column("estimated_unit_price", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("is_trade_relevant", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["item_type_id"], ["item_types.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["linked_character_id"], ["linked_eve_characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("eve_item_id"),
    )
    op.create_index("ix_character_assets_linked_character_id", "character_assets", ["linked_character_id"])
    op.create_index("ix_character_assets_eve_item_id", "character_assets", ["eve_item_id"], unique=True)

    op.create_table(
        "opportunity_analytics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("trade_opportunity_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_id", sa.Integer(), nullable=False),
        sa.Column("trend_percent", sa.Numeric(precision=10, scale=4), nullable=True),
        sa.Column("turnover_estimate", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("competition_score", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("stale_score", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("volatility_score", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("composite_score", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("ranking_explanation", sa.JSON(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["snapshot_id"], ["market_snapshots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["trade_opportunity_id"], ["trade_opportunities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trade_opportunity_id"),
    )
    op.create_index("ix_opportunity_analytics_trade_opportunity_id", "opportunity_analytics", ["trade_opportunity_id"], unique=True)
    op.create_index("ix_opportunity_analytics_snapshot_id", "opportunity_analytics", ["snapshot_id"])

    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("webhook_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_table(
        "notification_channels",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("channel_type", sa.String(length=32), nullable=False),
        sa.Column("destination", sa.String(length=500), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notification_channels_user_id", "notification_channels", ["user_id"])
    op.create_index("ix_notification_channels_channel_type", "notification_channels", ["channel_type"])

    op.create_table(
        "notification_deliveries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("generated_alert_id", sa.Integer(), nullable=True),
        sa.Column("channel_id", sa.Integer(), nullable=True),
        sa.Column("channel_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["channel_id"], ["notification_channels.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["generated_alert_id"], ["generated_alerts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notification_deliveries_user_id", "notification_deliveries", ["user_id"])
    op.create_index("ix_notification_deliveries_generated_alert_id", "notification_deliveries", ["generated_alert_id"])
    op.create_index("ix_notification_deliveries_channel_id", "notification_deliveries", ["channel_id"])

    op.create_table(
        "billing_customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column("provider_customer_id", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_customer_id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_billing_customers_provider_customer_id", "billing_customers", ["provider_customer_id"], unique=True)

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column("provider_subscription_id", sa.String(length=255), nullable=False),
        sa.Column("plan_code", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column(
            "cancel_at_period_end",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_subscription_id"),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])
    op.create_index("ix_subscriptions_provider_subscription_id", "subscriptions", ["provider_subscription_id"], unique=True)
    op.create_index("ix_subscriptions_plan_code", "subscriptions", ["plan_code"])

    op.create_table(
        "billing_entitlements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("feature_code", sa.String(length=64), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("limit_value", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="plan"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_billing_entitlements_user_id", "billing_entitlements", ["user_id"])
    op.create_index("ix_billing_entitlements_feature_code", "billing_entitlements", ["feature_code"])

    op.create_table(
        "billing_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mock"),
        sa.Column("event_type", sa.String(length=128), nullable=False),
        sa.Column("provider_event_id", sa.String(length=255), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_event_id"),
    )
    op.create_index("ix_billing_events_event_type", "billing_events", ["event_type"])
    op.create_index("ix_billing_events_provider_event_id", "billing_events", ["provider_event_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_billing_events_provider_event_id", table_name="billing_events")
    op.drop_index("ix_billing_events_event_type", table_name="billing_events")
    op.drop_table("billing_events")
    op.drop_index("ix_billing_entitlements_feature_code", table_name="billing_entitlements")
    op.drop_index("ix_billing_entitlements_user_id", table_name="billing_entitlements")
    op.drop_table("billing_entitlements")
    op.drop_index("ix_subscriptions_plan_code", table_name="subscriptions")
    op.drop_index("ix_subscriptions_provider_subscription_id", table_name="subscriptions")
    op.drop_index("ix_subscriptions_user_id", table_name="subscriptions")
    op.drop_table("subscriptions")
    op.drop_index("ix_billing_customers_provider_customer_id", table_name="billing_customers")
    op.drop_table("billing_customers")
    op.drop_index("ix_notification_deliveries_channel_id", table_name="notification_deliveries")
    op.drop_index("ix_notification_deliveries_generated_alert_id", table_name="notification_deliveries")
    op.drop_index("ix_notification_deliveries_user_id", table_name="notification_deliveries")
    op.drop_table("notification_deliveries")
    op.drop_index("ix_notification_channels_channel_type", table_name="notification_channels")
    op.drop_index("ix_notification_channels_user_id", table_name="notification_channels")
    op.drop_table("notification_channels")
    op.drop_table("notification_preferences")
    op.drop_index("ix_opportunity_analytics_snapshot_id", table_name="opportunity_analytics")
    op.drop_index("ix_opportunity_analytics_trade_opportunity_id", table_name="opportunity_analytics")
    op.drop_table("opportunity_analytics")
    op.drop_index("ix_character_assets_eve_item_id", table_name="character_assets")
    op.drop_index("ix_character_assets_linked_character_id", table_name="character_assets")
    op.drop_table("character_assets")
    op.drop_index("ix_character_market_orders_eve_order_id", table_name="character_market_orders")
    op.drop_index("ix_character_market_orders_linked_character_id", table_name="character_market_orders")
    op.drop_table("character_market_orders")
    op.drop_index("ix_character_wallet_snapshots_linked_character_id", table_name="character_wallet_snapshots")
    op.drop_table("character_wallet_snapshots")
    op.drop_index("ix_linked_eve_characters_character_name", table_name="linked_eve_characters")
    op.drop_index("ix_linked_eve_characters_character_id", table_name="linked_eve_characters")
    op.drop_index("ix_linked_eve_characters_user_id", table_name="linked_eve_characters")
    op.drop_table("linked_eve_characters")

    for table_name in ["generated_alerts", "alert_rules", "saved_filters", "watchlists"]:
        op.drop_constraint(f"fk_{table_name}_owner_user_id_users", table_name, type_="foreignkey")
        op.drop_index(f"ix_{table_name}_owner_user_id", table_name=table_name)
        op.drop_column(table_name, "owner_user_id")

    op.drop_index("ix_user_sessions_expires_at", table_name="user_sessions")
    op.drop_index("ix_user_sessions_session_token_hash", table_name="user_sessions")
    op.drop_index("ix_user_sessions_user_id", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")