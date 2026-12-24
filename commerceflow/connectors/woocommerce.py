"""Maps WooCommerce order webhooks (REST API v3 order objects) to canonical orders.

Reference: https://woocommerce.github.io/woocommerce-rest-api-docs/#webhooks
"""

import json
from collections.abc import Mapping
from decimal import ROUND_CEILING, Decimal
from typing import Any

from commerceflow.connectors.base import ProviderEvent
from commerceflow.core.config import get_settings
from commerceflow.core.contacts import normalize_phone
from commerceflow.core.errors import DomainError
from commerceflow.core.money import CENT
from commerceflow.core.security import signature_matches
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.domains.orders.schemas import OrderInput, OrderItemInput
from commerceflow.domains.payments.schemas import ChannelPayment
from commerceflow.models import OrderStatus, PaymentKind, PaymentMethod

# WooCommerce status -> our status. "on-hold" means placed but awaiting payment.
STATUS_MAP = {
    "checkout-draft": OrderStatus.DRAFT,
    "pending": OrderStatus.DRAFT,
    "on-hold": OrderStatus.CONFIRMED,
    "processing": OrderStatus.PROCESSING,
    "completed": OrderStatus.DELIVERED,
    "cancelled": OrderStatus.CANCELLED,
    "failed": OrderStatus.CANCELLED,
    "refunded": OrderStatus.RETURNED,
}


# WooCommerce payment method -> ours. Plugins add many more, which count as "other".
METHOD_MAP = {
    "cod": PaymentMethod.CASH,
    "bacs": PaymentMethod.BANK_TRANSFER,
    "stripe": PaymentMethod.CARD,
}


def _map_status(status: str) -> OrderStatus:
    """Translate a status, refusing to guess when it is unknown."""
    if status not in STATUS_MAP:
        raise DomainError("unknown_status", f"WooCommerce status '{status}' is not mapped.")
    return STATUS_MAP[status]


def _utc(timestamp: str) -> str:
    """Mark a ``*_gmt`` timestamp, which arrives without a timezone, as UTC."""
    return f"{timestamp}+00:00"


def _map_customer(payload: dict[str, Any]) -> CustomerInput:
    """Build the customer from the billing address. Guests have customer id 0."""
    billing = payload["billing"]
    name = f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip()
    return CustomerInput(
        name=name or billing.get("email") or "Guest",
        email=billing.get("email"),
        phone=normalize_phone(billing.get("phone")),
        district=billing.get("city"),
        external_id=str(payload["customer_id"]) if payload.get("customer_id") else None,
    )


def _map_item(line: dict[str, Any]) -> OrderItemInput:
    """Build one line so that its total equals the provider's total to the cent.

    WooCommerce gives line amounts, not exact unit prices. The unit price is rounded
    up and the remainder goes into the discount, which therefore is never negative.
    """
    quantity = line["quantity"]
    unit_price = (Decimal(line["subtotal"]) / quantity).quantize(CENT, rounding=ROUND_CEILING)
    discount = quantity * unit_price - Decimal(line["total"]).quantize(CENT)
    return OrderItemInput(
        sku=line["sku"], quantity=quantity, unit_price=unit_price, discount=discount
    )


def _map_payments(payload: dict[str, Any]) -> list[ChannelPayment]:
    """Read the payment and the refunds. An order without a payment date is unpaid."""
    if not payload.get("date_paid_gmt"):
        return []
    method = METHOD_MAP.get(payload.get("payment_method", ""), PaymentMethod.OTHER)
    paid = ChannelPayment(
        external_id="paid",
        method=method,
        amount=Decimal(payload["total"]),
        reference=payload.get("transaction_id"),
        paid_at=_utc(payload["date_paid_gmt"]),  # type: ignore[arg-type]
    )
    refunds = [
        ChannelPayment(
            external_id=f"refund-{refund['id']}",
            kind=PaymentKind.REFUND,
            method=method,
            amount=abs(Decimal(refund["total"])),
            paid_at=_utc(payload["date_modified_gmt"]),  # type: ignore[arg-type]
        )
        for refund in payload.get("refunds", [])
    ]
    return [paid, *refunds]


class WooCommerceConnector:
    """Receives order webhooks from a WooCommerce store."""

    name = "woocommerce"

    def is_ping(self, body: bytes) -> bool:
        """Recognise the unsigned test request sent when a webhook is first saved."""
        return body.startswith(b"webhook_id=")

    def verify(self, headers: Mapping[str, str], body: bytes) -> bool:
        """Check the base64 HMAC-SHA256 signature of the raw body."""
        secret = get_settings().woocommerce_webhook_secret
        return signature_matches(secret, body, headers.get("x-wc-webhook-signature", ""))

    def parse(self, headers: Mapping[str, str], body: bytes) -> list[ProviderEvent]:
        """Read the event details, which WooCommerce puts in headers."""
        return [
            ProviderEvent(
                external_event_id=headers["x-wc-webhook-delivery-id"],
                event_type=headers["x-wc-webhook-topic"],
                payload=json.loads(body),
            )
        ]

    def to_record(self, payload: dict[str, Any]) -> OrderInput:
        """Map a WooCommerce order object to the canonical order."""
        return OrderInput(
            source=self.name,
            external_order_id=str(payload["id"]),
            customer=_map_customer(payload),
            status=_map_status(payload["status"]),
            ordered_at=_utc(payload["date_created_gmt"]),  # type: ignore[arg-type]
            source_updated_at=_utc(payload["date_modified_gmt"]),  # type: ignore[arg-type]
            currency=payload["currency"],
            items=[_map_item(line) for line in payload["line_items"]],
            shipping=Decimal(payload["shipping_total"]),
            tax=Decimal(payload["total_tax"]),
            expected_total=Decimal(payload["total"]),
            payments=_map_payments(payload),
            notes=payload.get("customer_note"),
        )
