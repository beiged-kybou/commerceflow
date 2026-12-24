"""Builds order lines and works out totals. Shared by staff orders and channel orders."""

from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy.orm import Session

from commerceflow.core.errors import DomainError
from commerceflow.core.money import sum_money
from commerceflow.domains.orders.schemas import OrderItemInput
from commerceflow.domains.products.service import products_by_sku
from commerceflow.models import Order, OrderItem

# Largest difference accepted between a provider's total and ours.
TOTAL_TOLERANCE = Decimal("0.01")


def build_items(session: Session, items: Sequence[OrderItemInput]) -> list[OrderItem]:
    """Turn validated lines into database rows linked to their products."""
    products = products_by_sku(session, (item.sku for item in items))
    return [
        OrderItem(
            line_number=number,
            product=products[item.sku],
            line_total=item.total,
            **item.model_dump(),
        )
        for number, item in enumerate(items, start=1)
    ]


def set_totals(order: Order, shipping: Decimal, tax: Decimal) -> None:
    """Calculate the order totals from its lines."""
    order.subtotal = sum_money(item.line_total for item in order.items)
    order.shipping = shipping
    order.tax = tax
    order.grand_total = sum_money([order.subtotal, shipping, tax])


def check_total(order: Order, expected_total: Decimal | None) -> None:
    """Reject an order whose total disagrees with what the provider stated."""
    if expected_total is None or abs(order.grand_total - expected_total) <= TOTAL_TOLERANCE:
        return
    raise DomainError(
        "total_mismatch", f"The lines add up to {order.grand_total}, not {expected_total}."
    )
