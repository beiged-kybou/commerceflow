"""What callers may send and what they get back for products."""

from pydantic import BaseModel, ConfigDict

from commerceflow.domains.fields import CurrencyCode, MoneyAmount, ShortText
from commerceflow.domains.stock.schemas import StockView


class ProductInput(BaseModel):
    """A product to add, or to update when its SKU already exists."""

    sku: ShortText
    name: ShortText
    category: ShortText
    unit_price: MoneyAmount
    currency: CurrencyCode = "BDT"


class ProductChanges(BaseModel):
    """Fields staff may edit. Fields left out stay as they are."""

    name: ShortText | None = None
    category: ShortText | None = None
    unit_price: MoneyAmount | None = None
    is_active: bool | None = None


class ProductView(ProductInput):
    """A product as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    is_active: bool
    stock: StockView | None
