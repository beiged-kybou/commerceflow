"""Records orders exactly once, whichever channel they come from."""

from collections.abc import Sequence
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError, DomainError
from commerceflow.core.money import sum_money
from commerceflow.db.queries import get_or_404
from commerceflow.domains.audit import service as audit
from commerceflow.domains.customers.service import resolve_customer
from commerceflow.domains.orders.schemas import ManualOrderInput, OrderInput, OrderItemInput
from commerceflow.domains.orders.status import can_reach, can_step
from commerceflow.domains.products.service import products_by_sku
from commerceflow.models import Customer, Order, OrderItem, OrderStatus, User

MANUAL_SOURCE = "manual"
# Largest difference accepted between a provider's total and ours.
TOTAL_TOLERANCE = Decimal("0.01")


class Outcome(StrEnum):
    """What recording an order did."""

    CREATED = "created"
    UPDATED = "updated"
    STALE = "stale"


def find_order(session: Session, source: str, external_order_id: str) -> Order | None:
    """Return the order a source already sent under this id."""
    return session.scalar(
        select(Order).where(Order.source == source, Order.external_order_id == external_order_id)
    )


def build_items(session: Session, items: Sequence[OrderItemInput]) -> list[OrderItem]:
    """Turn validated lines into database rows linked to their products."""
    products = products_by_sku(session, (item.sku for item in items))
    return [
        OrderItem(
            line_number=number,
            product_id=products[item.sku].id,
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


def is_stale(order: Order, details: OrderInput) -> bool:
    """Tell whether a message is older than what the order already reflects."""
    if order.source_updated_at is None or details.source_updated_at is None:
        return False
    return details.source_updated_at < order.source_updated_at


def _create_from_channel(session: Session, details: OrderInput) -> Order:
    """Add an order that this source has not sent before."""
    match = resolve_customer(session, details.source, details.customer)
    order = Order(
        source=details.source,
        external_order_id=details.external_order_id,
        customer=match.customer,
        customer_match_reason=match.reason,
        status=details.status,
        ordered_at=details.ordered_at,
        source_updated_at=details.source_updated_at,
        currency=details.currency,
        notes=details.notes,
        items=build_items(session, details.items),
    )
    set_totals(order, details.shipping, details.tax)
    check_total(order, details.expected_total)
    session.add(order)
    return order


def _update_from_channel(session: Session, order: Order, details: OrderInput) -> None:
    """Bring an existing order in line with a newer message from its source."""
    if not can_reach(OrderStatus(order.status), details.status):
        raise ConflictError(
            "invalid_status_change", f"An order cannot go from {order.status} to {details.status}."
        )
    replacement_items = build_items(session, details.items)
    order.items.clear()
    session.flush()  # frees the line numbers before the new lines take them
    order.items.extend(replacement_items)
    order.status = details.status
    order.currency = details.currency
    order.notes = details.notes
    order.source_updated_at = details.source_updated_at or order.source_updated_at
    set_totals(order, details.shipping, details.tax)
    check_total(order, details.expected_total)


def record_order(session: Session, details: OrderInput) -> Outcome:
    """Create or update the one order this message describes."""
    order = find_order(session, details.source, details.external_order_id)
    if order is None:
        _create_from_channel(session, details)
        outcome = Outcome.CREATED
    elif is_stale(order, details):
        outcome = Outcome.STALE
    else:
        _update_from_channel(session, order, details)
        outcome = Outcome.UPDATED
    session.flush()
    return outcome


def create_manual_order(
    session: Session, actor: User, details: ManualOrderInput, request_key: str
) -> Order:
    """Create a draft order; repeating the same request key returns the first one."""
    existing = find_order(session, MANUAL_SOURCE, request_key)
    if existing:
        return existing
    order = Order(
        source=MANUAL_SOURCE,
        external_order_id=request_key,
        customer=get_or_404(session, Customer, details.customer_id),
        customer_match_reason="chosen_by_staff",
        status=OrderStatus.DRAFT,
        ordered_at=details.ordered_at,
        currency=details.currency,
        notes=details.notes,
        items=build_items(session, details.items),
    )
    set_totals(order, details.shipping, details.tax)
    session.add(order)
    session.flush()
    audit.record(session, actor, "create", order, after={"grand_total": order.grand_total})
    return order


def change_status(session: Session, actor: User, order: Order, target: OrderStatus) -> None:
    """Move an order one step along its life, as requested by staff."""
    if not can_step(OrderStatus(order.status), target):
        raise ConflictError(
            "invalid_status_change", f"An order cannot go from {order.status} to {target}."
        )
    audit.update_record(session, actor, order, {"status": target})
