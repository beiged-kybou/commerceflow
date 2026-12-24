"""What staff do with orders: write one down and move it along."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError
from commerceflow.db.base import utc_now
from commerceflow.db.queries import get_or_404
from commerceflow.domains.audit import service as audit
from commerceflow.domains.deliveries.service import note_status
from commerceflow.domains.orders.building import build_items, set_totals
from commerceflow.domains.orders.schemas import ManualOrderInput
from commerceflow.domains.orders.status import can_step
from commerceflow.domains.stock.holdings import holding_of
from commerceflow.domains.stock.service import follow_order, require_available
from commerceflow.models import Customer, Order, OrderStatus, User

MANUAL_SOURCE = "manual"


def find_order(session: Session, source: str, external_order_id: str) -> Order | None:
    """Return the order a source already sent under this id."""
    return session.scalar(
        select(Order).where(Order.source == source, Order.external_order_id == external_order_id)
    )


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
    session.refresh(order, with_for_update={"of": Order})
    if not can_step(OrderStatus(order.status), target):
        raise ConflictError(
            "invalid_status_change", f"An order cannot go from {order.status} to {target}."
        )
    if target is OrderStatus.CONFIRMED:
        require_available(session, order)
    before = holding_of(order.status, order.items)
    audit.update_record(session, actor, order, {"status": target})
    follow_order(session, order, before, holding_of(order.status, order.items))
    note_status(order, utc_now())
    session.flush()
