"""Previewing and committing files."""

from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from commerceflow.models import Customer, Order, Role
from tests.conftest import Headers

HEADER = (
    "source,external_order_id,ordered_at,customer_external_id,customer_email,"
    "currency,status,sku,quantity,unit_price,discount_amount\n"
)
GOOD_ORDER = (
    "marketplace,M-1,2026-12-23T13:10:00+06:00,C-1,a@example.com,BDT,confirmed,SKU-001,2,450.00,0\n"
    "marketplace,M-1,2026-12-23T13:10:00+06:00,C-1,a@example.com,BDT,confirmed,SKU-002,1,900.00,50\n"
)
HALF_BAD_ORDER = (
    "marketplace,M-2,2026-12-23T13:10:00+06:00,C-2,,BDT,confirmed,SKU-001,1,450.00,0\n"
    "marketplace,M-2,not-a-date,C-2,,BDT,confirmed,SKU-002,1,900.00,0\n"
)
UNKNOWN_SKU_ORDER = "marketplace,M-3,2026-12-23T13:10:00+06:00,C-3,,BDT,confirmed,NOPE,1,1.00,0\n"


def upload(client: TestClient, headers: Headers, content: str) -> dict[str, Any]:
    """Upload an order file and return its preview."""
    response = client.post(
        "/api/v1/imports",
        data={"kind": "orders"},
        files={"file": ("orders.csv", content)},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def test_preview_changes_nothing_and_commit_applies(
    client: TestClient, session: Session, catalogue: None, sign_in: Callable[[Role], Headers]
) -> None:
    headers = sign_in(Role.MANAGER)
    preview = upload(client, headers, HEADER + GOOD_ORDER + HALF_BAD_ORDER + UNKNOWN_SKU_ORDER)
    assert (preview["row_count"], preview["new_count"], preview["rejected_count"]) == (5, 1, 2)
    assert {error["code"] for error in preview["errors"]} >= {"unknown_sku"}
    assert session.scalar(select(func.count()).select_from(Order)) == 0
    assert session.scalar(select(func.count()).select_from(Customer)) == 0

    url = f"/api/v1/imports/{preview['id']}/commit"
    assert client.post(url, headers=headers).status_code == 200
    assert client.post(url, headers=headers).status_code == 409
    session.rollback()
    order = session.scalars(select(Order)).one()
    assert (order.external_order_id, len(order.items)) == ("M-1", 2)
    assert str(order.grand_total) == "1750.00"


def test_importing_again_updates_instead_of_duplicating(
    client: TestClient, catalogue: None, sign_in: Callable[[Role], Headers]
) -> None:
    headers = sign_in(Role.MANAGER)
    first = upload(client, headers, HEADER + GOOD_ORDER)
    client.post(f"/api/v1/imports/{first['id']}/commit", headers=headers)
    second = upload(client, headers, HEADER + GOOD_ORDER)
    assert (second["new_count"], second["update_count"]) == (0, 1)


def test_error_report_lists_row_and_reason(
    client: TestClient, catalogue: None, sign_in: Callable[[Role], Headers]
) -> None:
    headers = sign_in(Role.MANAGER)
    preview = upload(client, headers, HEADER + UNKNOWN_SKU_ORDER)
    report = client.get(f"/api/v1/imports/{preview['id']}/errors.csv", headers=headers).text
    assert report.splitlines()[1].startswith("2,,unknown_sku,")
