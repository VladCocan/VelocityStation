from __future__ import annotations

from fastapi.testclient import TestClient


def test_auth_register_login_logout_and_me_flow(
    client: TestClient,
    auth_payload: dict[str, str],
) -> None:
    register_response = client.post("/api/v1/auth/register", json=auth_payload)

    assert register_response.status_code == 201
    register_payload = register_response.json()
    session_token = register_payload["session"]["session_token"]
    headers = {"Authorization": f"Bearer {session_token}"}

    me_response = client.get("/api/v1/auth/me", headers=headers)
    assert me_response.status_code == 200
    assert me_response.json()["authenticated"] is True
    assert me_response.json()["user"]["email"] == auth_payload["email"]
    assert me_response.json()["user"]["groups"] == []
    assert me_response.json()["user"]["is_admin"] is False

    logout_response = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_response.status_code == 204

    me_after_logout_response = client.get("/api/v1/auth/me", headers=headers)
    assert me_after_logout_response.status_code == 200
    assert me_after_logout_response.json() == {"authenticated": False, "user": None}

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": auth_payload["email"], "password": auth_payload["password"]},
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["display_name"] == auth_payload["display_name"]


def test_admin_endpoints_require_admin_group(
    client: TestClient,
    auth_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    non_admin_response = client.get("/api/v1/admin/overview", headers=auth_headers)
    assert non_admin_response.status_code == 403
    assert non_admin_response.json()["detail"] == "Admin access required"

    admin_response = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert admin_response.status_code == 200
    payload = admin_response.json()
    assert payload["total_users"] >= 1
    assert payload["admin_users"] >= 1
    assert any("admins" in user["groups"] for user in payload["recent_users"])


def test_billing_overview_bootstraps_default_plan(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    response = client.get("/api/v1/billing/overview", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["current_plan_code"] == "free"
    assert payload["current_plan_label"] == "Free"
    assert payload["subscription_status"] == "active"
    assert {feature["code"] for feature in payload["plans"]} == {"free", "pro"}
    entitlement_limits = {
        entitlement["feature_code"]: entitlement["limit_value"]
        for entitlement in payload["entitlements"]
    }
    assert entitlement_limits["watchlists"] == 2
    assert entitlement_limits["saved_filters"] == 3
    assert entitlement_limits["alert_rules"] == 3


def test_protected_dashboard_apis_require_authentication(client: TestClient) -> None:
    protected_endpoints = [
        "/api/v1/watchlists",
        "/api/v1/saved-filters",
        "/api/v1/alerts/rules",
        "/api/v1/alerts",
        "/api/v1/billing/overview",
        "/api/v1/notifications/preferences",
    ]

    for path in protected_endpoints:
        response = client.get(path)
        assert response.status_code == 401, path
        assert response.json()["detail"] == "Authentication required"


def test_authenticated_dashboard_api_flow(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    ingest_response = client.post("/api/v1/market/ingest", json={"provider": "mock", "seed": 901})
    assert ingest_response.status_code == 201
    snapshot_id = ingest_response.json()["snapshot_id"]

    recompute_response = client.post(
        "/api/v1/opportunities/recompute",
        json={"snapshot_id": snapshot_id, "min_profit_per_unit": "10.00"},
    )
    assert recompute_response.status_code == 200

    watchlist_response = client.post(
        "/api/v1/watchlists",
        json={"name": "Dashboard watchlist"},
        headers=auth_headers,
    )
    assert watchlist_response.status_code == 201
    watchlist_id = watchlist_response.json()["id"]

    saved_filter_response = client.post(
        "/api/v1/saved-filters",
        json={
            "name": "Dashboard scope",
            "filter_json": {"min_estimated_profit": "1000", "limit": 10},
        },
        headers=auth_headers,
    )
    assert saved_filter_response.status_code == 201

    rule_response = client.post(
        "/api/v1/alerts/rules",
        json={
            "name": "Dashboard rule",
            "rule_json": {"min_estimated_profit": "1000"},
        },
        headers=auth_headers,
    )
    assert rule_response.status_code == 201

    evaluate_response = client.post(
        "/api/v1/alerts/evaluate",
        json={"snapshot_id": snapshot_id, "scope_type": "default"},
        headers=auth_headers,
    )
    assert evaluate_response.status_code == 200

    watchlists_response = client.get("/api/v1/watchlists", headers=auth_headers)
    assert watchlists_response.status_code == 200
    assert watchlists_response.json()["total"] == 1
    assert watchlists_response.json()["items"][0]["id"] == watchlist_id

    saved_filters_response = client.get("/api/v1/saved-filters", headers=auth_headers)
    assert saved_filters_response.status_code == 200
    assert saved_filters_response.json()["total"] == 1

    alerts_response = client.get("/api/v1/alerts", headers=auth_headers)
    assert alerts_response.status_code == 200
    assert alerts_response.json()["total"] >= 1

    notifications_response = client.get(
        "/api/v1/notifications/preferences",
        headers=auth_headers,
    )
    assert notifications_response.status_code == 200
    assert notifications_response.json()["in_app_enabled"] is True