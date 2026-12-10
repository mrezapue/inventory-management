"""Tests for the restocking order endpoints."""
from datetime import datetime

import pytest

import main


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """restocking_orders is module-level state; isolate each test."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


def _payload():
    return {
        "items": [
            {"sku": "WDG-001", "name": "Industrial Widget Type A", "quantity": 150,
             "unit_cost": 10.0, "total_cost": 1500.0},
            {"sku": "GSK-203", "name": "High-Temperature Gasket", "quantity": 100,
             "unit_cost": 5.0, "total_cost": 500.0},
        ],
        "total_budget": 5000,
    }


class TestRestockingOrders:
    def test_list_empty(self, client):
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_order(self, client):
        response = client.post("/api/restocking-orders", json=_payload())
        assert response.status_code == 200
        order = response.json()
        assert order["order_number"] == "RST-0001"
        assert order["status"] == "Submitted"
        assert order["total_cost"] == 2000.0
        assert order["total_budget"] == 5000
        assert len(order["items"]) == 2

    def test_lead_time_matches_delivery_date(self, client):
        order = client.post("/api/restocking-orders", json=_payload()).json()
        assert order["lead_time_days"] == 14
        created = datetime.fromisoformat(order["created_date"])
        delivery = datetime.fromisoformat(order["estimated_delivery"])
        assert (delivery - created).days == order["lead_time_days"]

    def test_created_order_is_listed(self, client):
        client.post("/api/restocking-orders", json=_payload())
        client.post("/api/restocking-orders", json=_payload())
        orders = client.get("/api/restocking-orders").json()
        assert [o["order_number"] for o in orders] == ["RST-0001", "RST-0002"]

    def test_invalid_payload_rejected(self, client):
        response = client.post("/api/restocking-orders", json={"items": []})
        assert response.status_code == 422
