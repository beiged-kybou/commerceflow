"""Keeps stock in step with orders and with what people count on the shelf."""

from collections.abc import Iterable

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError
from commerceflow.db.base import utc_now
from commerceflow.domains.stock.holdings import SETS_ASIDE, Holding, difference, holding_of
from commerceflow.domains.stock.schemas import StockCount
from commerceflow.models import Order, OrderItem, OrderStatus, Product, StockLevel, StockMovement


def is_low() -> ColumnElement[bool]:
    """Match stock levels that are at or below their reorder level."""
    return StockLevel.on_hand - StockLevel.reserved <= StockLevel.reorder_level


def _lock_levels(session: Session, product_ids: Iterable[str]) -> dict[str, StockLevel]:
    """Lock the tracked products among these, always in the same order to avoid deadlocks."""
    statement = (
        select(StockLevel)
        .where(StockLevel.product_id.in_(set(product_ids)))
        .order_by(StockLevel.product_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return {level.product_id: level for level in session.scalars(statement)}


def _move(
    session: Session, level: StockLevel, change: int, reason: str, order: Order | None = None
) -> None:
    """Change the number on the shelf and write down why."""
    if level.on_hand + change < 0:
        name = session.get_one(Product, level.product_id).name
        raise ConflictError(
            "out_of_stock", f"Only {level.on_hand} of {name} on the shelf. Count the stock first."
        )
    level.on_hand += change
    session.add(
        StockMovement(
            product_id=level.product_id,
            order_id=order.id if order else None,
            change=change,
            on_hand_after=level.on_hand,
            reason=reason,
        )
    )


def _was_gone_when_counted(order: Order, before: Holding, level: StockLevel) -> bool:
    """Tell whether an old order arrives late, already shipped: the count left it out."""
    is_new_here = not before.reserved and not before.shipped
    return is_new_here and order.ordered_at < level.counted_at


def follow_order(session: Session, order: Order, before: Holding, after: Holding) -> None:
    """Apply the difference between what an order held and what it holds now."""
    reserved = difference(after.reserved, before.reserved)
    shipped = difference(after.shipped, before.shipped)
    for product_id, level in _lock_levels(session, {*reserved, *shipped}).items():
        level.reserved += reserved.get(product_id, 0)
        change = -shipped.get(product_id, 0)
        if change and not _was_gone_when_counted(order, before, level):
            _move(session, level, change, f"order_{order.status}", order)


def require_available(session: Session, order: Order) -> None:
    """Refuse to promise goods that are not there. Untracked products always pass."""
    wanted = holding_of(OrderStatus.CONFIRMED, order.items).reserved
    for product_id, level in _lock_levels(session, wanted).items():
        if level.available < wanted[product_id]:
            name = session.get_one(Product, product_id).name
            raise ConflictError(
                "out_of_stock", f"Only {max(level.available, 0)} of {name} available."
            )


def _reserved_by_open_orders(session: Session, product_id: str) -> int:
    """Add up what confirmed orders already need of a product."""
    return (
        session.scalar(
            select(func.coalesce(func.sum(OrderItem.quantity), 0))
            .join(Order)
            .where(OrderItem.product_id == product_id, Order.status.in_(SETS_ASIDE))
        )
        or 0
    )


def record_count(session: Session, product: Product, count: StockCount) -> StockLevel:
    """Set the shelf to the number counted; the first count starts the tracking."""
    level = _lock_levels(session, [product.id]).get(product.id)
    if level is None:
        reserved = _reserved_by_open_orders(session, product.id)
        level = StockLevel(product_id=product.id, on_hand=0, reserved=reserved)
        session.add(level)
        product.stock = level
    level.reorder_level = count.reorder_level
    level.counted_at = utc_now()
    if change := count.on_hand - level.on_hand:
        _move(session, level, change, "counted")
    session.flush()
    return level
