"""From a message on a social channel to a customer and a lead."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.connectors.meta import SIGNATURE_HEADER, sign
from commerceflow.domains.events import processor
from commerceflow.models import Customer, Lead, Role, SourceEvent
from tests.conftest import Headers

URL = "/api/v1/webhooks/meta"
NOTIFICATIONS = json.loads(Path("tests/fixtures/meta_notifications.json").read_text("utf-8"))


def deliver(client: TestClient, name: str) -> int:
    """Send a signed sample notification and process it."""
    body = json.dumps(NOTIFICATIONS[name]).encode()
    headers = {SIGNATURE_HEADER: sign("test-meta-secret", body)}
    status = client.post(URL, content=body, headers=headers).status_code
    processor.drain_queue(10)
    return status


@pytest.fixture
def agent(sign_in: Callable[[Role], Headers]) -> Headers:
    """Sign in an agent."""
    return sign_in(Role.AGENT)


def inbox(client: TestClient, headers: Headers) -> list[dict[str, Any]]:
    """Return all conversations."""
    return client.get("/api/v1/conversations", headers=headers).json()["data"]


def test_batch_becomes_one_conversation_and_repeats_are_ignored(
    client: TestClient, session: Session, agent: Headers
) -> None:
    assert [deliver(client, "messenger") for _ in range(2)] == [200, 200]
    (conversation,) = inbox(client, agent)
    assert [m["direction"] for m in conversation["messages"]] == ["inbound", "outbound"]
    assert len(session.scalars(select(SourceEvent)).all()) == 2


def test_forged_notification_is_refused(client: TestClient) -> None:
    headers = {SIGNATURE_HEADER: sign("another-secret", b"{}")}
    assert client.post(URL, content=b"{}", headers=headers).status_code == 401


def test_whatsapp_sender_is_recognised_by_phone(
    client: TestClient, session: Session, agent: Headers
) -> None:
    session.add(Customer(name="Sheena N.", phone="+16505551234"))
    session.commit()
    deliver(client, "whatsapp")
    (conversation,) = inbox(client, agent)
    assert conversation["customer"]["name"] == "Sheena N."


def test_contact_becomes_customer_and_lead(
    client: TestClient, session: Session, agent: Headers
) -> None:
    deliver(client, "whatsapp_username")
    (conversation,) = inbox(client, agent)
    assert conversation["customer"] is None
    url = f"/api/v1/conversations/{conversation['id']}"
    saved = client.post(f"{url}/customer", json={"name": "Ana"}, headers=agent)
    assert saved.json()["data"]["customer"]["name"] == "Ana"
    assert client.post(f"{url}/customer", json={"name": "Ana"}, headers=agent).status_code == 409

    lead = client.post(f"{url}/lead", json={"title": "Wants a scarf"}, headers=agent)
    assert lead.status_code == 201
    stored = session.scalars(select(Lead)).one()
    assert (stored.source, stored.customer_id) == (
        "whatsapp",
        saved.json()["data"]["customer"]["id"],
    )
    assert client.post(f"{url}/lead", json={"title": "Again"}, headers=agent).status_code == 409


def test_handled_conversation_reopens_when_they_write_again(
    client: TestClient, agent: Headers
) -> None:
    deliver(client, "whatsapp")
    (conversation,) = inbox(client, agent)
    url = f"/api/v1/conversations/{conversation['id']}/status"
    client.post(url, json={"status": "handled"}, headers=agent)
    again = json.loads(json.dumps(NOTIFICATIONS["whatsapp"]))
    again["entry"][0]["changes"][0]["value"]["messages"][0]["id"] = "wamid.next"
    NOTIFICATIONS["again"] = again
    deliver(client, "again")
    assert inbox(client, agent)[0]["status"] == "open"


def test_meta_can_confirm_the_address(client: TestClient) -> None:
    query = {
        "hub.mode": "subscribe",
        "hub.challenge": "1158201444",
        "hub.verify_token": "test-token",
    }
    assert client.get(URL, params=query).text == "1158201444"
    assert client.get(URL, params=query | {"hub.verify_token": "wrong"}).status_code == 403
