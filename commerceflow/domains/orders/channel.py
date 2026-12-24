"""Records orders from outside channels exactly once, however often they are sent."""

from enum import StrEnum

from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError
from commerceflow.db.base import utc_now
from commerceflow.domains.customers.service import resolve_customer
from commerceflow.domains.deliveries.service import apply_channel_delivery, note_status
from commerceflow.domains.orders.building import build_items, check_total, set_totals
from commerceflow.domains.orders.schemas import OrderInput
from commerceflow.domains.orders.service import find_order
from commerceflow.domains.orders.status import can_reach
from commerceflow.domains.payments.service import record_channel_payments
from commerceflow.domains.stock.holdings import NOTHING, Holding, holding_of
from commerceflow.domains.stock.service import follow_order
from commerceflow.models import Order, OrderStatus


class Outcome(StrEnum):
    """What recording an order did."""

    CREATED = "created"
    UPDATED = "updated"
    STALE = "stale"


def is_stale(order: Order, details: OrderInput) -> bool:
    """Tell whether a message is older than what the order already reflects."""
    if order.source_updated_at is None or details.source_updated_at is None:
        return False
    return details.source_updated_at < order.source_updated_at


def _create(session: Session, details: OrderInput) -> Order:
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
    session.add(order)
    return order


def _update(session: Session, order: Order, details: OrderInput) -> None:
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


def _apply_consequences(
    session: Session, order: Order, details: OrderInput, before: Holding
) -> None:
    """Bring totals, stock, delivery and payments in line with the order."""
    set_totals(order, details.shipping, details.tax)
    check_total(order, details.expected_total)
    session.flush()
    follow_order(session, order, before, holding_of(order.status, order.items))
    apply_channel_delivery(order, details.delivery)
    note_status(order, details.source_updated_at or utc_now())
    record_channel_payments(session, order, details.payments)
    session.flush()


def record_order(session: Session, details: OrderInput) -> Outcome:
    """Create or update the one order this message describes."""
    order = find_order(session, details.source, details.external_order_id)
    if order and is_stale(order, details):
        return Outcome.STALE
    if order is None:
        _apply_consequences(session, _create(session, details), details, NOTHING)
        return Outcome.CREATED
    before = holding_of(order.status, order.items)
    _update(session, order, details)
    _apply_consequences(session, order, details, before)
    return Outcome.UPDATED
