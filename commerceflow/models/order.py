"""Orders and their lines: the canonical record that every channel maps to."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from commerceflow.db.base import Base, Money, primary_key
from commerceflow.models.customer import Customer
from commerceflow.models.delivery import Delivery
from commerceflow.models.payment import Payment
from commerceflow.models.product import Product


class OrderStatus(StrEnum):
    """Stages of an order, from first note to final outcome."""

    DRAFT = "draft"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class Order(Base):
    """An order header. ``source`` and ``external_order_id`` together stop duplicates."""

    __tablename__ = "orders"
    __table_args__ = (UniqueConstraint("source", "external_order_id"),)

    id: Mapped[str] = primary_key("ord")
    source: Mapped[str] = mapped_column(index=True)
    external_order_id: Mapped[str]
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    customer_match_reason: Mapped[str]
    status: Mapped[str] = mapped_column(index=True)
    ordered_at: Mapped[datetime] = mapped_column(index=True)
    source_updated_at: Mapped[datetime | None]
    currency: Mapped[str]
    subtotal: Mapped[Money]
    shipping: Mapped[Money]
    tax: Mapped[Money]
    grand_total: Mapped[Money]
    notes: Mapped[str | None]

    customer: Mapped[Customer] = relationship(lazy="joined")
    items: Mapped[list["OrderItem"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="OrderItem.line_number"
    )
    payments: Mapped[list[Payment]] = relationship(lazy="selectin", order_by=Payment.paid_at)
    delivery: Mapped[Delivery | None] = relationship(lazy="selectin")


class OrderItem(Base):
    """One product line. The SKU is copied so history survives catalogue edits."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        UniqueConstraint("order_id", "line_number"),
    )

    id: Mapped[str] = primary_key("oit")
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    line_number: Mapped[int]
    sku: Mapped[str]
    quantity: Mapped[int]
    unit_price: Mapped[Money]
    discount: Mapped[Money]
    line_total: Mapped[Money]

    product: Mapped[Product] = relationship(lazy="joined")

    @property
    def product_name(self) -> str:
        """The current name of the product."""
        return self.product.name
