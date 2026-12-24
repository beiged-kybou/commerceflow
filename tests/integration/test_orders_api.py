"""Staff order workflow, idempotency and permissions."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.models import AuditLog, Role
from tests.conftest import Headers

SignIn = Callable[[Role], Headers]


def create_order(client: TestClient, headers: Headers, key: str = "k1") -> dict[str, Any]:
    """Create a customer if needed and one manual order for them."""
    customer = client.post("/api/v1/customers", json={"name": "Buyer"}, headers=headers).json()
    details = {
        "customer_id": customer["data"]["id"],
        "ordered_at": "2026-12-24T10:30:00+06:00",
        "items": [{"sku": "SKU-001", "quantity": 2, "unit_price": "450.00"}],
        "shipping": "60.00",
    }
    response = client.post(
        "/api/v1/orders", json=details, headers=headers | {"Idempotency-Key": key}
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def test_total_is_calculated_and_new_order_is_a_draft(
    client: TestClient, catalogue: None, sign_in: SignIn
) -> None:
    order = create_order(client, sign_in(Role.AGENT))
    assert (order["grand_total"], order["status"]) == ("960.00", "draft")
    assert order["items"][0]["product_name"] == "Cotton panjabi"
    assert order["next_statuses"] == ["confirmed", "cancelled"]


def test_same_idempotency_key_returns_the_first_order(
    client: TestClient, catalogue: None, sign_in: SignIn
) -> None:
    headers = sign_in(Role.AGENT)
    assert create_order(client, headers)["id"] == create_order(client, headers)["id"]


def test_status_change_is_checked_and_audited(
    client: TestClient, session: Session, catalogue: None, sign_in: SignIn
) -> None:
    headers = sign_in(Role.AGENT)
    url = f"/api/v1/orders/{create_order(client, headers)['id']}/status"
    assert client.post(url, json={"status": "delivered"}, headers=headers).status_code == 409
    assert client.post(url, json={"status": "confirmed"}, headers=headers).status_code == 200
    entry = session.scalars(select(AuditLog).where(AuditLog.action == "update")).one()
    assert (entry.before, entry.after) == ({"status": "draft"}, {"status": "confirmed"})


@pytest.mark.parametrize(
    ("role", "path", "expected"),
    [
        (Role.ANALYST, "/api/v1/reports/summary", 200),
        (Role.ANALYST, "/api/v1/customers", 403),
        (Role.AGENT, "/api/v1/imports", 403),
        (Role.MANAGER, "/api/v1/events", 403),
        (Role.ADMIN, "/api/v1/events", 200),
    ],
)
def test_roles_are_enforced(
    client: TestClient, sign_in: SignIn, role: Role, path: str, expected: int
) -> None:
    assert client.get(path, headers=sign_in(role)).status_code == expected


def test_anonymous_requests_are_refused(client: TestClient) -> None:
    assert client.get("/api/v1/orders").status_code == 401
