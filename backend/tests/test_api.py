from __future__ import annotations


def test_health_endpoint_returns_dependency_status(client):
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "backend"
    assert {dependency["name"] for dependency in payload["dependencies"]} == {"database", "redis"}


def test_market_ingest_and_latest_snapshot_flow(client):
    ingest_response = client.post("/api/v1/market/ingest", json={"provider": "mock", "seed": 77})

    assert ingest_response.status_code == 201
    ingest_payload = ingest_response.json()
    assert ingest_payload["stations_ingested"] == 3
    assert ingest_payload["item_types_ingested"] == 4
    assert ingest_payload["summaries_ingested"] == 12

    latest_snapshot_response = client.get("/api/v1/market/snapshots/latest")

    assert latest_snapshot_response.status_code == 200
    latest_snapshot_payload = latest_snapshot_response.json()
    assert latest_snapshot_payload["snapshot_id"] == ingest_payload["snapshot_id"]
    assert latest_snapshot_payload["region_name"] == "The Forge"
    assert latest_snapshot_payload["summary_count"] == 12
    assert len(latest_snapshot_payload["summaries"]) == 12


def test_market_ingest_uses_default_provider_when_not_supplied(client):
    ingest_response = client.post("/api/v1/market/ingest", json={"seed": 88})

    assert ingest_response.status_code == 201
    ingest_payload = ingest_response.json()
    assert ingest_payload["source"] == "mock"
    assert ingest_payload["summaries_ingested"] == 12


def test_market_ingest_esi_provider_returns_not_implemented(client):
    ingest_response = client.post("/api/v1/market/ingest", json={"provider": "esi", "seed": 12})

    assert ingest_response.status_code in {400, 503}
    payload = ingest_response.json()
    assert "ESI_" in payload["detail"] or "configured" in payload["detail"]


def test_admin_esi_config_check_endpoint(client):
    response = client.get("/api/v1/admin/esi/config-check")

    assert response.status_code == 200
    payload = response.json()
    assert payload["selected_provider"] in {"mock", "esi"}
    assert "live_ready" in payload


def test_recompute_and_filtered_opportunity_query_flow(client):
    ingest_response = client.post("/api/v1/market/ingest", json={"provider": "mock", "seed": 321})
    snapshot_id = ingest_response.json()["snapshot_id"]

    recompute_response = client.post(
        "/api/v1/opportunities/recompute",
        json={
            "snapshot_id": snapshot_id,
            "fees": {
                "broker_fee_percent": "1.25",
                "transaction_tax_percent": "3.20",
                "hauling_buffer_percent": "0.40",
            },
            "min_profit_per_unit": "10.00",
        },
    )

    assert recompute_response.status_code == 200
    recompute_payload = recompute_response.json()
    assert recompute_payload["snapshot_id"] == snapshot_id
    assert recompute_payload["opportunities_created"] >= 1

    opportunities_response = client.get(
        "/api/v1/opportunities",
        params={"snapshot_id": snapshot_id, "min_estimated_profit": 1000, "limit": 10},
    )

    assert opportunities_response.status_code == 200
    opportunities_payload = opportunities_response.json()
    assert opportunities_payload["snapshot_id"] == snapshot_id
    assert opportunities_payload["total"] >= 1
    assert len(opportunities_payload["items"]) >= 1
    assert opportunities_payload["items"][0]["estimated_profit"] is not None


def test_watchlist_crud_and_item_management(client, auth_headers):
    client.post("/api/v1/market/ingest", json={"provider": "mock", "seed": 17})

    create_response = client.post(
        "/api/v1/watchlists",
        json={"name": "Core minerals", "description": "Fast-moving baseline items"},
        headers=auth_headers,
    )

    assert create_response.status_code == 201
    watchlist_payload = create_response.json()
    assert watchlist_payload["name"] == "Core minerals"
    assert watchlist_payload["scope_type"] == "default"

    add_item_response = client.post(
        f"/api/v1/watchlists/{watchlist_payload['id']}/items",
        json={"item_type_id": 1, "notes": "Monitor spread changes"},
        headers=auth_headers,
    )

    assert add_item_response.status_code == 201
    item_payload = add_item_response.json()
    assert item_payload["item_type_id"] == 1

    list_response = client.get("/api/v1/watchlists", headers=auth_headers)
    assert list_response.status_code == 200
    listed_watchlists = list_response.json()["items"]
    assert len(listed_watchlists) == 1
    assert len(listed_watchlists[0]["items"]) == 1

    update_response = client.patch(
        f"/api/v1/watchlists/{watchlist_payload['id']}",
        json={"description": "Updated notes"},
        headers=auth_headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["description"] == "Updated notes"

    remove_item_response = client.delete(
        f"/api/v1/watchlists/{watchlist_payload['id']}/items/{item_payload['id']}",
        headers=auth_headers,
    )
    assert remove_item_response.status_code == 204


def test_saved_filter_validation_and_crud(client, auth_headers):
    invalid_response = client.post(
        "/api/v1/saved-filters",
        json={
            "name": "Broken scope",
            "filter_json": {"min_estimated_profit": -1, "limit": 0},
        },
        headers=auth_headers,
    )

    assert invalid_response.status_code == 422

    create_response = client.post(
        "/api/v1/saved-filters",
        json={
            "name": "High-profit routes",
            "filter_json": {
                "item_name": "Tritanium",
                "min_estimated_profit": "5000",
                "min_margin_percent": "1.25",
                "limit": 10,
            },
        },
        headers=auth_headers,
    )

    assert create_response.status_code == 201
    payload = create_response.json()
    assert payload["filter_json"]["item_name"] == "Tritanium"

    update_response = client.patch(
        f"/api/v1/saved-filters/{payload['id']}",
        json={"name": "Updated filter", "filter_json": {"limit": 20}},
        headers=auth_headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated filter"
    assert update_response.json()["filter_json"]["limit"] == 20


def test_alert_rule_evaluation_deduplication_and_read_flow(client, auth_headers):
    ingest_response = client.post("/api/v1/market/ingest", json={"provider": "mock", "seed": 321})
    snapshot_id = ingest_response.json()["snapshot_id"]
    recompute_response = client.post(
        "/api/v1/opportunities/recompute",
        json={
            "snapshot_id": snapshot_id,
            "fees": {
                "broker_fee_percent": "1.25",
                "transaction_tax_percent": "3.20",
                "hauling_buffer_percent": "0.40",
            },
            "min_profit_per_unit": "10.00",
        },
    )

    assert recompute_response.status_code == 200

    create_rule_response = client.post(
        "/api/v1/alerts/rules",
        json={
            "name": "Profit floor",
            "rule_json": {
                "min_estimated_profit": "1000",
                "min_margin_percent": "1.0",
            },
        },
        headers=auth_headers,
    )

    assert create_rule_response.status_code == 201
    rule_id = create_rule_response.json()["id"]

    evaluate_response = client.post(
        "/api/v1/alerts/evaluate",
        json={"snapshot_id": snapshot_id, "scope_type": "default"},
        headers=auth_headers,
    )

    assert evaluate_response.status_code == 200
    evaluate_payload = evaluate_response.json()
    assert evaluate_payload["evaluated_rules"] == 1
    assert evaluate_payload["generated_alerts"] >= 1

    second_evaluate_response = client.post(
        "/api/v1/alerts/evaluate",
        json={"snapshot_id": snapshot_id, "scope_type": "default"},
        headers=auth_headers,
    )
    assert second_evaluate_response.status_code == 200
    assert second_evaluate_response.json()["deduped_alerts"] >= 1

    alerts_response = client.get("/api/v1/alerts", headers=auth_headers)
    assert alerts_response.status_code == 200
    alerts_payload = alerts_response.json()
    assert alerts_payload["total"] >= 1
    alert_id = alerts_payload["items"][0]["id"]

    mark_read_response = client.patch(
        f"/api/v1/alerts/{alert_id}/read",
        json={"is_read": True},
        headers=auth_headers,
    )
    assert mark_read_response.status_code == 200
    assert mark_read_response.json()["is_read"] is True

    rule_disable_response = client.patch(
        f"/api/v1/alerts/rules/{rule_id}",
        json={"is_enabled": False},
        headers=auth_headers,
    )
    assert rule_disable_response.status_code == 200
    assert rule_disable_response.json()["is_enabled"] is False

    mark_all_response = client.patch(
        "/api/v1/alerts/read-all",
        json={"scope_type": "default"},
        headers=auth_headers,
    )
    assert mark_all_response.status_code == 200
    assert mark_all_response.json()["scope_type"] == "default"
    assert mark_all_response.json()["updated"] == 0
