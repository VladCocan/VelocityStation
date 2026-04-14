from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal
from app.main import app
from app.models.user import User


TABLES_TO_TRUNCATE = [
    "notification_deliveries",
    "notification_channels",
    "notification_preferences",
    "character_assets",
    "character_market_orders",
    "character_wallet_snapshots",
    "linked_eve_characters",
    "opportunity_analytics",
    "billing_events",
    "billing_entitlements",
    "subscriptions",
    "billing_customers",
    "user_sessions",
    "users",
    "generated_alerts",
    "alert_rules",
    "saved_filters",
    "watchlist_items",
    "watchlists",
    "trade_opportunities",
    "market_orders_summary",
    "market_snapshots",
    "stations_or_hubs",
    "item_types",
    "regions",
]


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    session = SessionLocal()
    try:
        session.execute(
            text(f"TRUNCATE TABLE {', '.join(TABLES_TO_TRUNCATE)} RESTART IDENTITY CASCADE")
        )
        session.commit()
        yield
    finally:
        session.execute(
            text(f"TRUNCATE TABLE {', '.join(TABLES_TO_TRUNCATE)} RESTART IDENTITY CASCADE")
        )
        session.commit()
        session.close()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_payload() -> dict[str, str]:
    return {
        "email": "pilot@example.com",
        "password": "supersecret123",
        "display_name": "Pilot Prime",
    }


@pytest.fixture
def auth_headers(client: TestClient, auth_payload: dict[str, str]) -> dict[str, str]:
    response = client.post("/api/v1/auth/register", json=auth_payload)
    assert response.status_code == 201
    session_token = response.json()["session"]["session_token"]
    return {"Authorization": f"Bearer {session_token}"}


@pytest.fixture
def admin_headers(client: TestClient, auth_payload: dict[str, str]) -> dict[str, str]:
    admin_payload = {
        **auth_payload,
        "email": "admin@example.com",
        "display_name": "Admin Prime",
    }
    response = client.post("/api/v1/auth/register", json=admin_payload)
    assert response.status_code == 201

    session = SessionLocal()
    try:
        user = session.scalar(select(User).where(User.email == admin_payload["email"]))
        assert user is not None
        user.group_names = "admins"
        session.commit()
    finally:
        session.close()

    session_token = response.json()["session"]["session_token"]
    return {"Authorization": f"Bearer {session_token}"}
