"""Sales leads, the activations that attract them, and follow-up tasks."""

from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, Money, primary_key


class LeadStage(StrEnum):
    """How far a possible sale has progressed."""

    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    WON = "won"
    LOST = "lost"


class TaskStatus(StrEnum):
    """Whether a follow-up still needs doing."""

    OPEN = "open"
    DONE = "done"


class ActivationStage(StrEnum):
    """How far a planned action has progressed."""

    PLANNED = "planned"
    RUNNING = "running"
    DONE = "done"
    CANCELLED = "cancelled"


class Activation(Base):
    """A campaign, fair or other action meant to bring in leads."""

    __tablename__ = "activations"

    id: Mapped[str] = primary_key("act")
    name: Mapped[str]
    channel: Mapped[str]
    stage: Mapped[str] = mapped_column(default=ActivationStage.PLANNED, index=True)
    starts_on: Mapped[date]
    ends_on: Mapped[date]
    budget: Mapped[Money]
    spent: Mapped[Money]
    currency: Mapped[str]


class Lead(Base):
    """A possible sale that has not become an order yet."""

    __tablename__ = "leads"

    id: Mapped[str] = primary_key("led")
    title: Mapped[str]
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"))
    source: Mapped[str]
    stage: Mapped[str] = mapped_column(default=LeadStage.NEW, index=True)
    estimated_value: Mapped[Money]
    currency: Mapped[str]
    activation_id: Mapped[str | None] = mapped_column(ForeignKey("activations.id"), index=True)


class Task(Base):
    """Something a staff member must do by a certain time."""

    __tablename__ = "tasks"

    id: Mapped[str] = primary_key("tsk")
    title: Mapped[str]
    due_at: Mapped[datetime] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(default=TaskStatus.OPEN, index=True)
    completed_at: Mapped[datetime | None]
    lead_id: Mapped[str | None] = mapped_column(ForeignKey("leads.id"))
    order_id: Mapped[str | None] = mapped_column(ForeignKey("orders.id"))
    activation_id: Mapped[str | None] = mapped_column(ForeignKey("activations.id"), index=True)
