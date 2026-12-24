"""What callers may send and what they get back for stock."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from commerceflow.domains.fields import ShortText

Quantity = Annotated[int, Field(ge=0, le=1_000_000)]


class StockCount(BaseModel):
    """The number found on the shelf. Counting a product starts tracking it."""

    on_hand: Quantity
    reorder_level: Quantity = 0


class StockRow(StockCount):
    """One line of a stock count file."""

    sku: ShortText


class StockView(BaseModel):
    """The stock of a product as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    on_hand: int
    reserved: int
    available: int
    reorder_level: int


class MovementView(BaseModel):
    """One change to the number on the shelf."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    change: int
    on_hand_after: int
    reason: str
    created_at: datetime
