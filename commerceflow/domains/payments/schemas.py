"""What callers may send and what they get back for payments."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from commerceflow.domains.fields import OptionalText, ShortText
from commerceflow.models import PaymentKind, PaymentMethod, PaymentStatus

PositiveAmount = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]


class PaymentInput(BaseModel):
    """Money that a staff member received or gave back."""

    kind: PaymentKind = PaymentKind.PAYMENT
    method: PaymentMethod
    amount: PositiveAmount
    reference: OptionalText = None


class ChannelPayment(PaymentInput):
    """A payment that a shop reports. The id is the shop's own."""

    external_id: ShortText
    paid_at: AwareDatetime


class PaymentView(BaseModel):
    """A payment as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: PaymentKind
    method: PaymentMethod
    amount: Decimal
    reference: str | None
    paid_at: datetime


class Settlement(BaseModel):
    """How the payments of an order add up."""

    status: PaymentStatus
    due: Decimal
    refundable: Decimal
