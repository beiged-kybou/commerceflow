"""Stock, deliveries and payments follow an order through its life."""

from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from commerceflow.db.base import utc_now
from commerceflow.domains.events.simulator import build_event
from commerceflow.domains.orders.channel import record_order
from commerceflow.domains.orders.schemas import OrderInput
from commerceflow.models import Role
from tests.conftest import Headers

ORDER_TOTAL = "2900.00"


@pytest.fixture
def staff(client: TestClient, catalogue: None, sign_in: Callable[[Role], Headers]) -> Headers:
    """Sign in a manager in a shop with five units of SKU-001 on the shelf."""
    headers = sign_in(Role.MANAGER)
    count_shelf(client, headers, 5)
    return headers


def product(client: TestClient, headers: Headers) -> dict[str, Any]:
    """Return SKU-001."""
    return client.get("/api/v1/products", headers=headers).json()["data"][0]


def count_shelf(client: TestClient, headers: Headers, on_hand: int) -> None:
    """Record a stock count for SKU-001."""
    url = f"/api/v1/products/{product(client, headers)['id']}/stock"
    body = {"on_hand": on_hand, "reorder_level": 2}
    assert client.post(url, json=body, headers=headers).status_code == 200


def shelf(client: TestClient, headers: Headers) -> tuple[int, int]:
    """Return how many units are on the shelf and how many are set aside."""
    stock = product(client, headers)["stock"]
    return stock["on_hand"], stock["reserved"]


def new_order(client: TestClient, headers: Headers, quantity: int = 2) -> str:
    """Write down a draft order for SKU-001 and return its address."""
    customer = client.post("/api/v1/customers", json={"name": "Buyer"}, headers=headers).json()
    order = {
        "customer_id": customer["data"]["id"],
        "ordered_at": utc_now().isoformat(),
        "items": [{"sku": "SKU-001", "quantity": quantity, "unit_price": "1450.00"}],
    }
    created = client.post("/api/v1/orders", json=order, headers=headers).json()["data"]
    return f"/api/v1/orders/{created['id']}"


def move(client: TestClient, headers: Headers, url: str, *statuses: str) -> Any:
    """Move an order through several statuses and return the last response."""
    for status in statuses:
        response = client.post(f"{url}/status", json={"status": status}, headers=headers)
    return response


def pay(client: TestClient, headers: Headers, url: str, key: str, **details: str) -> Any:
    """Record a payment with an idempotency key."""
    body = {"method": "cash", **details}
    return client.post(f"{url}/payments", json=body, headers=headers | {"Idempotency-Key": key})


def test_shelf_follows_the_order(client: TestClient, staff: Headers) -> None:
    url = new_order(client, staff)
    assert shelf(client, staff) == (5, 0)
    move(client, staff, url, "confirmed")
    assert shelf(client, staff) == (5, 2)
    order = move(client, staff, url, "processing", "shipped").json()["data"]
    assert shelf(client, staff) == (3, 0)
    assert order["delivery"]["shipped_at"] and not order["delivery"]["delivered_at"]
    assert move(client, staff, url, "delivered", "returned").status_code == 200
    assert shelf(client, staff) == (5, 0)

    movements = f"/api/v1/products/{product(client, staff)['id']}/stock/movements"
    changes = [row["change"] for row in client.get(movements, headers=staff).json()["data"]]
    assert changes == [2, -2, 5]


def test_cancelling_frees_the_goods(client: TestClient, staff: Headers) -> None:
    move(client, staff, new_order(client, staff), "confirmed", "cancelled")
    assert shelf(client, staff) == (5, 0)


def test_staff_cannot_promise_more_than_is_available(client: TestClient, staff: Headers) -> None:
    assert move(client, staff, new_order(client, staff, 4), "confirmed").status_code == 200
    refused = move(client, staff, new_order(client, staff, 2), "confirmed")
    assert refused.status_code == 409
    assert refused.json()["errors"][0]["code"] == "out_of_stock"
    assert shelf(client, staff) == (5, 4)


def shop_order(status: str, quantity: int, ordered_at: str | None = None) -> OrderInput:
    """Return an order as a shop would report it."""
    data = build_event("SKU-001")["data"] | {"source": "website", "status": status}
    data["items"][0]["quantity"] = quantity
    return OrderInput.model_validate(data | ({"ordered_at": ordered_at} if ordered_at else {}))


def test_shop_may_sell_more_than_there_is(
    client: TestClient, session: Session, staff: Headers
) -> None:
    record_order(session, shop_order("confirmed", 7))
    session.commit()
    assert product(client, staff)["stock"]["available"] == -2


def test_old_order_does_not_empty_a_shelf_counted_later(
    client: TestClient, session: Session, staff: Headers
) -> None:
    record_order(session, shop_order("delivered", 3, "2026-01-05T10:00:00+06:00"))
    session.commit()
    assert shelf(client, staff) == (5, 0)


def test_first_count_includes_open_orders(
    client: TestClient, session: Session, catalogue: None, sign_in: Callable[[Role], Headers]
) -> None:
    record_order(session, shop_order("confirmed", 3))
    session.commit()
    headers = sign_in(Role.MANAGER)
    count_shelf(client, headers, 10)
    assert shelf(client, headers) == (10, 3)


def test_payments_never_exceed_what_is_due(client: TestClient, staff: Headers) -> None:
    url = new_order(client, staff)
    assert pay(client, staff, url, "early", amount="1.00").status_code == 409
    move(client, staff, url, "confirmed")
    assert pay(client, staff, url, "a", amount="2900.01").status_code == 409
    first = pay(client, staff, url, "b", amount="900.00").json()["data"]
    assert (first["settlement"]["status"], first["settlement"]["due"]) == ("partly_paid", "2000.00")
    repeated = pay(client, staff, url, "b", amount="900.00").json()["data"]
    assert len(repeated["payments"]) == 1
    paid = pay(client, staff, url, "c", amount="2000.00").json()["data"]
    assert (paid["settlement"]["status"], paid["settlement"]["due"]) == ("paid", "0.00")


def test_refund_is_limited_to_what_was_paid(client: TestClient, staff: Headers) -> None:
    url = new_order(client, staff)
    move(client, staff, url, "confirmed")
    pay(client, staff, url, "a", amount=ORDER_TOTAL)
    move(client, staff, url, "cancelled")
    assert pay(client, staff, url, "b", kind="refund", amount="3000.00").status_code == 409
    refunded = pay(client, staff, url, "c", kind="refund", amount=ORDER_TOTAL).json()["data"]
    assert refunded["settlement"]["status"] == "refunded"


def test_promised_day_that_passed_is_overdue(client: TestClient, staff: Headers) -> None:
    url = new_order(client, staff)
    move(client, staff, url, "confirmed")
    details = {"courier": "Local courier", "promised_on": "2026-01-01"}
    order = client.patch(f"{url}/delivery", json=details, headers=staff).json()["data"]
    assert order["delivery"]["is_overdue"]
    work = client.get("/api/v1/reports/summary", headers=staff).json()["data"]["open_work"]
    assert work["late_deliveries"] == 1
    assert len(client.get("/api/v1/orders?late=true", headers=staff).json()["data"]) == 1
    move(client, staff, url, "processing", "shipped", "delivered")
    assert client.get("/api/v1/orders?late=true", headers=staff).json()["data"] == []


def test_low_stock_can_be_listed(client: TestClient, staff: Headers) -> None:
    low = "/api/v1/products?low_stock=true"
    assert client.get(low, headers=staff).json()["data"] == []
    count_shelf(client, staff, 2)
    assert [row["sku"] for row in client.get(low, headers=staff).json()["data"]] == ["SKU-001"]
