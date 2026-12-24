"""Buyers, and the ids other systems use for them."""

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key


class Customer(Base):
    """A person or business that buys. Phone numbers are stored as E.164."""

    __tablename__ = "customers"

    id: Mapped[str] = primary_key("cus")
    name: Mapped[str]
    email: Mapped[str | None] = mapped_column(index=True)
    phone: Mapped[str | None] = mapped_column(index=True)
    district: Mapped[str | None]


class CustomerIdentifier(Base):
    """Links a customer to their id in an outside system."""

    __tablename__ = "customer_identifiers"
    __table_args__ = (UniqueConstraint("provider", "external_id"),)

    id: Mapped[str] = primary_key("cid")
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), index=True)
    provider: Mapped[str]
    external_id: Mapped[str]
