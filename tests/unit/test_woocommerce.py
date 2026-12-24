"""Mapping of WooCommerce orders to the canonical contract."""

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from commerceflow.connectors.woocommerce import WooCommerceConnector
from commerceflow.core.errors import DomainError
from commerceflow.models import OrderStatus

FIXTURE = Path("tests/fixtures/woocommerce_order.json")


@pytest.fixture
def payload() -> dict[str, Any]:
    """Return a WooCommerce order object."""
    return json.loads(FIXTURE.read_text())


def test_order_maps_to_canonical_fields(payload: dict[str, Any]) -> None:
    order = WooCommerceConnector().to_record(payload)
    assert order.external_order_id == "1042"
    assert order.status is OrderStatus.PROCESSING
    assert order.customer.phone == "+8801712345678"
    assert order.ordered_at.isoformat() == "2026-12-23T07:10:00+00:00"


def test_line_total_matches_provider_when_unit_price_does_not_divide(
    payload: dict[str, Any],
) -> None:
    item = WooCommerceConnector().to_record(payload).items[0]
    assert item.unit_price == Decimal("333.34")
    assert item.total == Decimal("990.00")


def test_unknown_status_is_refused(payload: dict[str, Any]) -> None:
    with pytest.raises(DomainError, match="not mapped"):
        WooCommerceConnector().to_record({**payload, "status": "custom"})
