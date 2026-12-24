"""Keeps the parcel of an order up to date."""

from datetime import datetime

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from commerceflow.core.calendar import today
from commerceflow.domains.audit import service as audit
from commerceflow.domains.deliveries.schemas import ChannelDelivery, DeliveryDetails
from commerceflow.models import Delivery, Order, OrderStatus, User

# Orders whose parcel is still expected.
ON_THE_WAY = [OrderStatus.CONFIRMED, OrderStatus.PROCESSING, OrderStatus.SHIPPED]


def is_late() -> ColumnElement[bool]:
    """Match orders, joined with their parcel, whose promised day has passed."""
    return Order.status.in_(ON_THE_WAY) & (Delivery.promised_on < today())


def _delivery_of(order: Order) -> Delivery:
    """Return the parcel of an order, starting its record when there is none."""
    if order.delivery is None:
        order.delivery = Delivery()
    return order.delivery


def edit_delivery(session: Session, actor: User, order: Order, details: DeliveryDetails) -> None:
    """Save what staff know about the parcel."""
    delivery = _delivery_of(order)
    session.flush()
    audit.update_record(session, actor, delivery, details.model_dump(exclude_unset=True))


def note_status(order: Order, at: datetime) -> None:
    """Remember when a parcel left and when it arrived."""
    if order.status == OrderStatus.SHIPPED:
        delivery = _delivery_of(order)
        delivery.shipped_at = delivery.shipped_at or at
    elif order.status == OrderStatus.DELIVERED:
        delivery = _delivery_of(order)
        delivery.delivered_at = delivery.delivered_at or at


def apply_channel_delivery(order: Order, details: ChannelDelivery | None) -> None:
    """Take over what a shop reports, keeping what it leaves out."""
    if details is None:
        return
    delivery = _delivery_of(order)
    for name, value in details.model_dump(exclude_none=True).items():
        setattr(delivery, name, value)
