"""The catalogue of things that can be sold."""

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from commerceflow.db.base import Base, Money, primary_key
from commerceflow.models.stock import StockLevel


class Product(Base):
    """A sellable item, identified across channels by its SKU."""

    __tablename__ = "products"
    __table_args__ = (CheckConstraint("unit_price >= 0", name="unit_price_not_negative"),)

    id: Mapped[str] = primary_key("prd")
    sku: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    category: Mapped[str]
    unit_price: Mapped[Money]
    currency: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)

    stock: Mapped[StockLevel | None] = relationship(lazy="selectin")
