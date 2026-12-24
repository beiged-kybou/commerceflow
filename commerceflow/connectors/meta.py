"""Reads messages that Meta forwards from Messenger, Instagram and WhatsApp.

One notification can carry many messages. Receipts, statuses and anything else that is
not a message are ignored.

References, checked in December 2026:
https://developers.facebook.com/docs/graph-api/webhooks/getting-started
https://developers.facebook.com/documentation/business-messaging/messenger-platform/webhooks/webhook-events/messages
https://developers.facebook.com/documentation/business-messaging/whatsapp/webhooks/reference/messages
"""

import hashlib
import hmac
import json
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime
from typing import Any

from commerceflow.connectors.base import ProviderEvent
from commerceflow.core.config import get_settings
from commerceflow.core.contacts import normalize_phone
from commerceflow.core.errors import PermissionDeniedError
from commerceflow.domains.conversations.schemas import MessageInput
from commerceflow.models import Direction

SIGNATURE_HEADER = "x-hub-signature-256"
SIGNATURE_PREFIX = "sha256="
EVENT_TYPE = "message.received"
# "object" of a notification -> our channel name.
PAGE_CHANNELS = {"page": "facebook", "instagram": "instagram"}
WHATSAPP_OBJECT = "whatsapp_business_account"


def sign(secret: str, body: bytes) -> str:
    """Return the signature header Meta sends for a body."""
    return SIGNATURE_PREFIX + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def answer_challenge(mode: str, token: str, challenge: str) -> str:
    """Prove to Meta that this address is ours, once, when the webhook is set up."""
    expected = get_settings().meta_verify_token
    if (
        mode != "subscribe"
        or not expected
        or not hmac.compare_digest(token.encode(), expected.encode())
    ):
        raise PermissionDeniedError("wrong_verify_token", "The verify token does not match.")
    return challenge


def _page_messages(channel: str, entry: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield the messages of a Messenger or Instagram entry with their ids."""
    for event in entry.get("messaging", []):
        message = event.get("message", {})
        if "mid" not in message or message.get("is_deleted"):
            continue
        # An echo is our own reply, written in another app. The customer is then the recipient.
        is_reply = bool(message.get("is_echo"))
        attachments = message.get("attachments", [])
        yield (
            message["mid"],
            {
                "channel": channel,
                "contact_id": event["recipient" if is_reply else "sender"]["id"],
                "direction": Direction.OUTBOUND if is_reply else Direction.INBOUND,
                "text": message.get("text") or _describe(a["type"] for a in attachments),
                "sent_at": _time(event["timestamp"] / 1000),
            },
        )


def _whatsapp_messages(entry: dict[str, Any]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Yield the messages of a WhatsApp entry with their ids.

    People are identified by their user id: those with a username may hide their phone number.
    """
    for change in entry.get("changes", []):
        value = change["value"]
        names = {
            contact.get("user_id") or contact.get("wa_id"): contact.get("profile", {}).get("name")
            for contact in value.get("contacts", [])
        }
        for message in value.get("messages", []):
            contact_id = message.get("from_user_id") or message["from"]
            yield (
                message["id"],
                {
                    "channel": "whatsapp",
                    "contact_id": contact_id,
                    "contact_name": names.get(contact_id),
                    "contact_phone": normalize_phone(f"+{message.get('from', '')}"),
                    "direction": Direction.INBOUND,
                    "text": message.get("text", {}).get("body") or _describe([message["type"]]),
                    "sent_at": _time(int(message["timestamp"])),
                },
            )


def _describe(kinds: Any) -> str:
    """Stand in for a message without text, such as a photo."""
    return ", ".join(f"[{kind}]" for kind in kinds) or "[no text]"


def _time(seconds: float) -> str:
    """Turn a Unix time into ISO 8601."""
    return datetime.fromtimestamp(seconds, UTC).isoformat()


class MetaConnector:
    """Receives messages for every Meta channel at one address."""

    name = "meta"

    def is_ping(self, body: bytes) -> bool:
        """Return false: Meta tests an address with a GET request instead."""
        return False

    def verify(self, headers: Mapping[str, str], body: bytes) -> bool:
        """Check the SHA-256 signature made with the app secret."""
        secret = get_settings().meta_app_secret
        signature = headers.get(SIGNATURE_HEADER, "")
        return bool(secret) and hmac.compare_digest(sign(secret, body).encode(), signature.encode())

    def parse(self, headers: Mapping[str, str], body: bytes) -> list[ProviderEvent]:
        """Split a notification into one event per message, already without Meta's names."""
        notification = json.loads(body)
        kind = notification["object"]
        found: list[tuple[str, dict[str, Any]]] = []
        for entry in notification["entry"]:
            if kind == WHATSAPP_OBJECT:
                found.extend(_whatsapp_messages(entry))
            elif kind in PAGE_CHANNELS:
                found.extend(_page_messages(PAGE_CHANNELS[kind], entry))
        return [ProviderEvent(message_id, EVENT_TYPE, payload) for message_id, payload in found]

    def to_record(self, payload: dict[str, Any]) -> MessageInput:
        """Validate the message that ``parse`` prepared."""
        return MessageInput.model_validate(payload)
