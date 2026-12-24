"""How many of each product are on the shelf, and every change to that number."""

from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key, utc_now


class StockLevel(Base):
    """The stock of one product. A product without this record is not tracked.

    ``reserved`` may exceed ``on_hand``, because a web shop can sell more than there is.
    """

    __tablename__ = "stock_levels"
    __table_args__ = (
        CheckConstraint("on_hand >= 0", name="on_hand_not_negative"),
        CheckConstraint("reserved >= 0", name="reserved_not_negative"),
    )

    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    on_hand: Mapped[int]
    reserved: Mapped[int]
    reorder_level: Mapped[int] = mapped_column(default=0)
    counted_at: Mapped[datetime] = mapped_column(default=utc_now)

    @property
    def available(self) -> int:
        """What can still be promised. Below zero means more was sold than there is."""
        return self.on_hand - self.reserved


class StockMovement(Base):
    """One change to the number on the shelf. Rows are only ever added."""

    __tablename__ = "stock_movements"

    id: Mapped[str] = primary_key("stm")
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    order_id: Mapped[str | None] = mapped_column(ForeignKey("orders.id"))
    change: Mapped[int]
    on_hand_after: Mapped[int]
    reason: Mapped[str]
