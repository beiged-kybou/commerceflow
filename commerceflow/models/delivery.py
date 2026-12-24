"""How an order travels to its buyer."""

from datetime import date, datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key


class Delivery(Base):
    """The one parcel of an order. Its state is the status of the order."""

    __tablename__ = "deliveries"

    id: Mapped[str] = primary_key("dlv")
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), unique=True)
    courier: Mapped[str | None]
    tracking_reference: Mapped[str | None]
    promised_on: Mapped[date | None]
    shipped_at: Mapped[datetime | None]
    delivered_at: Mapped[datetime | None]
