"""The canonical order contract shared by the API, file imports and webhooks."""

from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, computed_field, model_validator

from commerceflow.core.money import ZERO, line_total
from commerceflow.domains.customers.schemas import CustomerInput, CustomerRef
from commerceflow.domains.deliveries.schemas import ChannelDelivery, DeliveryView
from commerceflow.domains.fields import CurrencyCode, MoneyAmount, OptionalText, ShortText
from commerceflow.domains.orders.status import NEXT_STATUSES
from commerceflow.domains.payments.schemas import ChannelPayment, PaymentView, Settlement
from commerceflow.domains.payments.settlement import settle
from commerceflow.models import OrderStatus


class OrderItemInput(BaseModel):
    """One product line. The discount is an amount for the whole line."""

    sku: ShortText
    quantity: int = Field(gt=0, le=100_000)
    unit_price: MoneyAmount
    discount: MoneyAmount = ZERO

    @model_validator(mode="after")
    def discount_fits_line(self) -> Self:
        """Reject a discount that is larger than the line itself."""
        if self.discount > self.quantity * self.unit_price:
            raise ValueError("The discount is larger than the line value.")
        return self

    @property
    def total(self) -> Decimal:
        """What the line costs after its discount."""
        return line_total(self.quantity, self.unit_price, self.discount)


class ManualOrderInput(BaseModel):
    """An order typed in by staff for an existing customer."""

    customer_id: str
    ordered_at: AwareDatetime
    currency: CurrencyCode = "BDT"
    items: list[OrderItemInput] = Field(min_length=1, max_length=200)
    shipping: MoneyAmount = ZERO
    tax: MoneyAmount = ZERO
    notes: OptionalText = None


class OrderInput(BaseModel):
    """An order from an outside channel, already mapped to our vocabulary."""

    source: ShortText
    external_order_id: ShortText
    customer: CustomerInput
    status: OrderStatus
    ordered_at: AwareDatetime
    source_updated_at: AwareDatetime | None = None
    currency: CurrencyCode
    items: list[OrderItemInput] = Field(min_length=1, max_length=200)
    shipping: MoneyAmount = ZERO
    tax: MoneyAmount = ZERO
    expected_total: MoneyAmount | None = None
    payments: list[ChannelPayment] = []
    delivery: ChannelDelivery | None = None
    notes: OptionalText = None


class StatusChange(BaseModel):
    """A request to move an order to another status."""

    status: OrderStatus


class OrderItemView(BaseModel):
    """An order line as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    sku: str
    product_name: str
    quantity: int
    unit_price: Decimal
    discount: Decimal
    line_total: Decimal


class OrderView(BaseModel):
    """An order as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    source: str
    external_order_id: str
    customer: CustomerRef
    customer_match_reason: str
    status: OrderStatus
    ordered_at: datetime
    currency: str
    subtotal: Decimal
    shipping: Decimal
    tax: Decimal
    grand_total: Decimal
    notes: str | None
    items: list[OrderItemView]
    payments: list[PaymentView]
    delivery: DeliveryView | None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def next_statuses(self) -> list[OrderStatus]:
        """The statuses staff may choose next, the usual one first."""
        return list(NEXT_STATUSES[self.status])

    @computed_field  # type: ignore[prop-decorator]
    @property
    def settlement(self) -> Settlement:
        """What is paid, due and refundable."""
        return settle(self.status, self.grand_total, self.payments)
