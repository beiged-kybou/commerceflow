"""Records payments once, whether staff type them in or a shop reports them."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError
from commerceflow.db.base import utc_now
from commerceflow.domains.audit import service as audit
from commerceflow.domains.payments.schemas import ChannelPayment, PaymentInput
from commerceflow.domains.payments.settlement import settle
from commerceflow.models import Order, OrderStatus, Payment, PaymentKind, User


def _is_recorded(session: Session, request_key: str) -> bool:
    """Tell whether this payment is already known."""
    return session.scalar(select(Payment.id).where(Payment.request_key == request_key)) is not None


def _check_amount(order: Order, details: PaymentInput) -> None:
    """Refuse to take more than is due or to return more than was paid."""
    balance = settle(order.status, order.grand_total, order.payments)
    if details.kind is PaymentKind.PAYMENT and details.amount > balance.due:
        raise ConflictError("more_than_due", f"Only {balance.due} is due on this order.")
    if details.kind is PaymentKind.REFUND and details.amount > balance.refundable:
        raise ConflictError("more_than_paid", f"Only {balance.refundable} can be refunded.")


def record_payment(
    session: Session, actor: User, order: Order, details: PaymentInput, request_key: str
) -> None:
    """Add a payment typed in by staff; repeating the same request key changes nothing."""
    session.refresh(order, with_for_update={"of": Order})
    if _is_recorded(session, request_key):
        return
    if order.status == OrderStatus.DRAFT:
        raise ConflictError("order_is_draft", "Confirm the order before recording a payment.")
    _check_amount(order, details)
    payment = Payment(request_key=request_key, paid_at=utc_now(), **details.model_dump())
    order.payments.append(payment)
    session.flush()
    audit.record(session, actor, details.kind, order, after=details.model_dump())


def record_channel_payments(
    session: Session, order: Order, payments: Iterable[ChannelPayment]
) -> None:
    """Add the payments a shop reports, skipping those it reported before."""
    for details in payments:
        request_key = f"{order.source}:{order.external_order_id}:{details.external_id}"
        if not _is_recorded(session, request_key):
            order.payments.append(
                Payment(request_key=request_key, **details.model_dump(exclude={"external_id"}))
            )
