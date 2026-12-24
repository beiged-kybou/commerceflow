"""What callers may send and what they get back for activations."""

from datetime import date
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, model_validator

from commerceflow.core.money import ZERO
from commerceflow.domains.fields import CurrencyCode, MoneyAmount, ShortText
from commerceflow.models import ActivationStage


class ActivationInput(BaseModel):
    """A planned action with its days and its budget."""

    name: ShortText
    channel: ShortText
    starts_on: date
    ends_on: date
    budget: MoneyAmount = ZERO
    currency: CurrencyCode = "BDT"

    @model_validator(mode="after")
    def ends_after_it_starts(self) -> Self:
        """Reject a last day before the first day."""
        if self.ends_on < self.starts_on:
            raise ValueError("The last day is before the first day.")
        return self


class ActivationChanges(BaseModel):
    """Fields staff may edit. Fields left out stay as they are."""

    name: ShortText | None = None
    stage: ActivationStage | None = None
    budget: MoneyAmount | None = None
    spent: MoneyAmount | None = None


class ActivationView(ActivationInput):
    """An activation with what came of it."""

    id: str
    stage: ActivationStage
    spent: Decimal
    leads: int
    won_leads: int
    won_value: Decimal
    open_tasks: int
