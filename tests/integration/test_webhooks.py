"""The path from a signed webhook to exactly one order."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from commerceflow.connectors.simulated import SIGNATURE_HEADER
from commerceflow.core.security import sign_payload
from commerceflow.domains.events import processor
from commerceflow.domains.events.simulator import KNOWN_SKU, UNKNOWN_SKU, build_event
from commerceflow.models import EventStatus, Order, Role, SourceEvent
from commerceflow.seed.catalogue import PRODUCTS
from tests.conftest import Headers

URL = "/api/v1/webhooks/simulated"
WOOCOMMERCE_ORDER = Path("tests/fixtures/woocommerce_order.json").read_bytes()


def send(client: TestClient, event: dict[str, Any]) -> int:
    """Deliver a correctly signed event and return the response status."""
    body = json.dumps(event).encode()
    headers = {SIGNATURE_HEADER: sign_payload("test-simulated-secret", body)}
    return client.post(URL, content=body, headers=headers).status_code


def order_count(session: Session) -> int:
    """Count the orders in the database."""
    return session.scalar(select(func.count()).select_from(Order)) or 0


def only_event(session: Session) -> SourceEvent:
    """Return the single stored event in its latest state."""
    session.rollback()
    return session.scalars(select(SourceEvent)).one()


def test_five_deliveries_make_one_order(
    client: TestClient, session: Session, catalogue: None
) -> None:
    event = build_event(KNOWN_SKU)
    assert [send(client, event) for _ in range(5)] == [200] * 5
    processor.drain_queue(10)
    assert order_count(session) == 1
    assert only_event(session).duplicate_count == 4


def test_bad_signature_is_refused_and_not_stored(client: TestClient, session: Session) -> None:
    response = client.post(URL, content=b"{}", headers={SIGNATURE_HEADER: "forged"})
    assert response.status_code == 401
    assert response.json()["errors"][0]["code"] == "invalid_signature"
    assert session.scalar(select(func.count()).select_from(SourceEvent)) == 0


def test_unknown_product_is_quarantined_then_replayed(
    client: TestClient, session: Session, catalogue: None, sign_in: Any
) -> None:
    admin = sign_in(Role.ADMIN)
    send(client, build_event(UNKNOWN_SKU))
    processor.drain_queue(10)
    event = only_event(session)
    assert (event.status, event.error_code) == (EventStatus.QUARANTINED, "unknown_sku")
    assert order_count(session) == 0

    product = PRODUCTS[0].model_copy(update={"sku": UNKNOWN_SKU}).model_dump(mode="json")
    assert client.post("/api/v1/products", json=product, headers=admin).status_code == 201
    assert client.post(f"/api/v1/events/{event.id}/replay", headers=admin).status_code == 200
    processor.drain_queue(10)
    assert only_event(session).status == EventStatus.PROCESSED
    assert order_count(session) == 1


def test_older_message_does_not_overwrite_newer_state(
    client: TestClient, session: Session, catalogue: None
) -> None:
    newer = build_event(KNOWN_SKU)
    newer["order"] |= {"status": "shipped", "source_updated_at": "2026-12-24T10:00:00Z"}
    older = json.loads(json.dumps(newer)) | {"event_id": "older"}
    older["order"] |= {"status": "confirmed", "source_updated_at": "2026-12-24T09:00:00Z"}
    send(client, newer)
    send(client, older)
    processor.drain_queue(10)
    assert session.scalars(select(Order.status)).all() == ["shipped"]


def test_unexpected_failure_is_retried_later(
    client: TestClient, session: Session, catalogue: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: Any) -> None:
        raise ConnectionError("temporary")

    monkeypatch.setattr(processor, "record_order", fail)
    send(client, build_event(KNOWN_SKU))
    processor.drain_queue(10)
    event = only_event(session)
    assert (event.status, event.attempts) == (EventStatus.PENDING, 1)
    assert event.next_attempt_at > event.created_at


def test_woocommerce_ping_and_order(client: TestClient, session: Session, catalogue: None) -> None:
    url = "/api/v1/webhooks/woocommerce"
    assert client.post(url, content=b"webhook_id=7").status_code == 200
    headers: Headers = {
        "x-wc-webhook-signature": sign_payload("test-woocommerce-secret", WOOCOMMERCE_ORDER),
        "x-wc-webhook-topic": "order.created",
        "x-wc-webhook-delivery-id": "d-1",
    }
    assert client.post(url, content=WOOCOMMERCE_ORDER, headers=headers).status_code == 200
    processor.drain_queue(10)
    order = session.scalars(select(Order)).one()
    assert (order.source, str(order.grand_total)) == ("woocommerce", "1050.00")
