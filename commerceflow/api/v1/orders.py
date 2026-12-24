"""Orders from every channel."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Header
from sqlalchemy import select

from commerceflow.api.dependencies import PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.orders import service
from commerceflow.domains.orders.schemas import ManualOrderInput, OrderView, StatusChange
from commerceflow.models import Order, OrderStatus

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=Envelope[list[OrderView]])
def list_orders(
    session: SessionDep,
    _: StaffUser,
    paging: PagingDep,
    status: OrderStatus | None = None,
    source: str | None = None,
) -> dict[str, Any]:
    """List orders, newest first, optionally by status and source."""
    statement = select(Order).order_by(Order.ordered_at.desc(), Order.id)
    if status:
        statement = statement.where(Order.status == status)
    if source:
        statement = statement.where(Order.source == source)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.get("/{order_id}", response_model=Envelope[OrderView])
def read_order(order_id: str, session: SessionDep, _: StaffUser) -> dict[str, Any]:
    """Return one order."""
    return wrap(get_or_404(session, Order, order_id))


@router.post("", status_code=201, response_model=Envelope[OrderView])
def create_order(
    details: ManualOrderInput,
    session: SessionDep,
    user: StaffUser,
    idempotency_key: Annotated[str | None, Header(max_length=100)] = None,
) -> dict[str, Any]:
    """Create a draft order. Send an Idempotency-Key header to make retries safe."""
    request_key = idempotency_key or uuid.uuid4().hex
    return wrap(service.create_manual_order(session, user, details, request_key))


@router.post("/{order_id}/status", response_model=Envelope[OrderView])
def change_order_status(
    order_id: str, change: StatusChange, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Move an order to its next status."""
    order = get_or_404(session, Order, order_id)
    service.change_status(session, user, order, change.status)
    return wrap(order)
