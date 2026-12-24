"""What callers may send and what they get back for leads and tasks."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict

from commerceflow.core.money import ZERO
from commerceflow.domains.fields import CurrencyCode, MoneyAmount, ShortText
from commerceflow.models import LeadStage, TaskStatus


class LeadInput(BaseModel):
    """A possible sale to follow."""

    title: ShortText
    source: ShortText
    customer_id: str | None = None
    estimated_value: MoneyAmount = ZERO
    currency: CurrencyCode = "BDT"
    activation_id: str | None = None


class LeadChanges(BaseModel):
    """Fields staff may edit. Fields left out stay as they are."""

    title: ShortText | None = None
    stage: LeadStage | None = None
    estimated_value: MoneyAmount | None = None


class LeadView(LeadInput):
    """A lead as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    stage: LeadStage
    created_at: datetime


class TaskInput(BaseModel):
    """A follow-up with a deadline."""

    title: ShortText
    due_at: AwareDatetime
    lead_id: str | None = None
    order_id: str | None = None
    activation_id: str | None = None


class TaskStatusChange(BaseModel):
    """A request to finish or reopen a task."""

    status: TaskStatus


class TaskView(TaskInput):
    """A task as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    status: TaskStatus
    completed_at: datetime | None
