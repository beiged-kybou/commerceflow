"""Meta notifications become canonical messages."""

import json
from pathlib import Path
from typing import Any

from commerceflow.connectors.meta import MetaConnector
from commerceflow.domains.conversations.schemas import MessageInput

NOTIFICATIONS = json.loads(Path("tests/fixtures/meta_notifications.json").read_text("utf-8"))


def read(name: str) -> list[MessageInput]:
    """Parse one of the sample notifications."""
    connector = MetaConnector()
    body: Any = json.dumps(NOTIFICATIONS[name]).encode()
    return [connector.to_record(event.payload) for event in connector.parse({}, body)]


def test_messenger_batch_keeps_messages_and_ignores_receipts() -> None:
    question, reply = read("messenger")
    assert (question.channel, question.contact_id) == ("facebook", "PSID-1")
    assert (question.direction, question.text) == ("inbound", "hello, world!")
    assert question.sent_at.isoformat() == "2016-03-23T00:25:52.478000+00:00"
    # Our own reply belongs to the same contact, not to our page.
    assert (reply.direction, reply.contact_id, reply.text) == ("outbound", "PSID-1", "[image]")


def test_whatsapp_text_has_name_and_phone() -> None:
    (message,) = read("whatsapp")
    assert (message.channel, message.contact_id) == ("whatsapp", "US.13491208655302741918")
    assert (message.contact_name, message.contact_phone) == ("Sheena Nelson", "+16505551234")


def test_whatsapp_contact_may_hide_the_phone_number() -> None:
    (message,) = read("whatsapp_username")
    assert (message.contact_id, message.contact_phone) == ("US.2", None)


def test_whatsapp_delivery_status_is_not_a_message() -> None:
    assert read("whatsapp_status") == []
