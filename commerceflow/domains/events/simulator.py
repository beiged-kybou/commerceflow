"""Sends made-up orders and messages through the real webhook intake, signature included."""

import json
import uuid
from typing import Any

from commerceflow.connectors.simulated import SIGNATURE_HEADER, SimulatedConnector
from commerceflow.core.config import get_settings
from commerceflow.core.security import sign_payload
from commerceflow.db.base import utc_now
from commerceflow.domains.events.intake import receive_webhook

KNOWN_SKU = "SKU-001"
UNKNOWN_SKU = "SKU-MISSING"
DUPLICATE_DELIVERIES = 5


def build_event(sku: str) -> dict[str, Any]:
    """Make an order event for one unit of a product."""
    unique = uuid.uuid4().hex[:10]
    return {
        "event_id": f"sim-{unique}",
        "event_type": "order.created",
        "data": {
            "external_order_id": f"SIM-{unique}",
            "customer": {"name": "Simulated Shopper", "external_id": "simulated-shopper"},
            "status": "confirmed",
            "ordered_at": utc_now().isoformat(),
            "currency": "BDT",
            "items": [{"sku": sku, "quantity": 1, "unit_price": "450.00"}],
            "shipping": "60.00",
        },
    }


def build_message(text: str = "Is the Cotton panjabi available in size M?") -> dict[str, Any]:
    """Make an event for one Instagram message from someone new."""
    unique = uuid.uuid4().hex[:10]
    return {
        "event_id": f"sim-{unique}",
        "event_type": "message.received",
        "data": {
            "channel": "instagram",
            "contact_id": f"simulated-{unique}",
            "contact_name": f"Simulated visitor {unique[:4]}",
            "direction": "inbound",
            "text": text,
            "sent_at": utc_now().isoformat(),
        },
    }


def deliver(event: dict[str, Any]) -> None:
    """Sign an event and hand it to the intake, as a provider would."""
    body = json.dumps(event).encode()
    signature = sign_payload(get_settings().simulated_webhook_secret, body)
    receive_webhook(SimulatedConnector(), {SIGNATURE_HEADER: signature}, body)


def run_scenario(scenario: str) -> int:
    """Deliver the events of a scenario and return how many were sent."""
    if scenario == "new_message":
        event = build_message()
    else:
        event = build_event(UNKNOWN_SKU if scenario == "unknown_product" else KNOWN_SKU)
    deliveries = DUPLICATE_DELIVERIES if scenario == "duplicate_delivery" else 1
    for _ in range(deliveries):
        deliver(event)
    return deliveries
