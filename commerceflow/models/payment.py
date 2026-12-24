"""Money received for orders and money given back."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, Money, primary_key


class PaymentKind(StrEnum):
    """Which way the money went."""

    PAYMENT = "payment"
    REFUND = "refund"


class PaymentMethod(StrEnum):
    """How the money was handed over."""

    CASH = "cash"
    MOBILE_WALLET = "mobile_wallet"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    OTHER = "other"


class PaymentStatus(StrEnum):
    """How much of an order is settled. Worked out from its payments, never stored."""

    UNPAID = "unpaid"
    PARTLY_PAID = "partly_paid"
    PAID = "paid"
    REFUNDED = "refunded"


class Payment(Base):
    """A record of money that already moved. Card numbers are never stored."""

    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    id: Mapped[str] = primary_key("pay")
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    # Makes a repeated request or webhook harmless.
    request_key: Mapped[str] = mapped_column(unique=True)
    kind: Mapped[str]
    method: Mapped[str]
    amount: Mapped[Money]
    reference: Mapped[str | None]
    paid_at: Mapped[datetime]
