"""Works out what is still due on an order. Nothing here is stored."""

from collections.abc import Iterable
from decimal import Decimal
from typing import Protocol

from commerceflow.core.money import ZERO, sum_money
from commerceflow.domains.payments.schemas import Settlement
from commerceflow.models import OrderStatus, PaymentKind, PaymentStatus

# Nobody owes anything for these orders.
CLOSED_WITHOUT_SALE = {OrderStatus.CANCELLED, OrderStatus.RETURNED}


class MoneyMoved(Protocol):
    """The parts of a payment that matter here."""

    @property
    def kind(self) -> str:
        """Payment or refund."""
        ...

    @property
    def amount(self) -> Decimal:
        """How much, always positive."""
        ...


def _status(total: Decimal, received: Decimal, returned: Decimal) -> PaymentStatus:
    """Name the state of an order's payments."""
    if received == ZERO:
        return PaymentStatus.PAID if total == ZERO else PaymentStatus.UNPAID
    if returned >= received:
        return PaymentStatus.REFUNDED
    return PaymentStatus.PAID if received >= total else PaymentStatus.PARTLY_PAID


def settle(order_status: str, total: Decimal, payments: Iterable[MoneyMoved]) -> Settlement:
    """Compare what came in and went out with what the order costs."""
    moved = list(payments)
    received = sum_money(p.amount for p in moved if p.kind == PaymentKind.PAYMENT)
    returned = sum_money(p.amount for p in moved if p.kind == PaymentKind.REFUND)
    due = ZERO if order_status in CLOSED_WITHOUT_SALE else max(total - received, ZERO)
    return Settlement(
        status=_status(total, received, returned),
        due=due,
        refundable=max(received - returned, ZERO),
    )
