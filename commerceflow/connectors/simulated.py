"""A stand-in shop and social channel, used for demos and tests without any outside account."""

import json
from collections.abc import Mapping
from typing import Any

from commerceflow.connectors.base import CanonicalRecord, ProviderEvent
from commerceflow.core.config import get_settings
from commerceflow.core.security import signature_matches
from commerceflow.domains.conversations.schemas import MessageInput
from commerceflow.domains.orders.schemas import OrderInput

SIGNATURE_HEADER = "x-commerceflow-signature"


class SimulatedConnector:
    """Accepts events that already use the canonical format."""

    name = "simulated"

    def is_ping(self, body: bytes) -> bool:
        """Return false: the simulator never sends connection tests."""
        return False

    def verify(self, headers: Mapping[str, str], body: bytes) -> bool:
        """Check the signature made with the shared secret."""
        secret = get_settings().simulated_webhook_secret
        return signature_matches(secret, body, headers.get(SIGNATURE_HEADER, ""))

    def parse(self, headers: Mapping[str, str], body: bytes) -> list[ProviderEvent]:
        """Read the envelope that wraps the order or message."""
        envelope = json.loads(body)
        return [ProviderEvent(envelope["event_id"], envelope["event_type"], envelope["data"])]

    def to_record(self, payload: dict[str, Any]) -> CanonicalRecord:
        """Validate a message or an order. Orders always count as coming from here."""
        if "contact_id" in payload:
            return MessageInput.model_validate(payload)
        return OrderInput.model_validate({**payload, "source": self.name})
