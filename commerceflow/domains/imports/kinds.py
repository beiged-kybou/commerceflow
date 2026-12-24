"""Describes each kind of file that can be imported and how to apply its records."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import groupby

from pydantic import AwareDatetime, BaseModel
from sqlalchemy.orm import Session

from commerceflow.core.errors import NotFoundError
from commerceflow.core.money import ZERO
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.domains.customers.service import resolve_customer
from commerceflow.domains.fields import CurrencyCode, MoneyAmount, OptionalText, ShortText
from commerceflow.domains.orders.channel import Outcome, record_order
from commerceflow.domains.orders.schemas import OrderInput, OrderItemInput
from commerceflow.domains.products.schemas import ProductInput
from commerceflow.domains.products.service import create_product, find_by_sku, products_by_sku
from commerceflow.domains.stock.schemas import StockRow
from commerceflow.domains.stock.service import record_count
from commerceflow.models import OrderStatus

IMPORT_PROVIDER = "import"


class OrderRow(BaseModel):
    """One line of an order file. Orders with several lines repeat the order columns."""

    source: ShortText
    external_order_id: ShortText
    ordered_at: AwareDatetime
    customer_external_id: OptionalText = None
    customer_name: OptionalText = None
    customer_email: OptionalText = None
    currency: CurrencyCode
    status: OrderStatus
    sku: ShortText
    quantity: int
    unit_price: MoneyAmount
    discount_amount: MoneyAmount = ZERO


def _order_key(row: OrderRow) -> tuple[str, str]:
    """Identify which order a line belongs to."""
    return row.source, row.external_order_id


def _order_from_lines(lines: list[OrderRow]) -> OrderInput:
    """Join the lines of one order. The first line supplies the shared columns."""
    first = lines[0]
    return OrderInput(
        source=first.source,
        external_order_id=first.external_order_id,
        customer=CustomerInput(
            name=first.customer_name or first.customer_email or "Unknown customer",
            email=first.customer_email,
            external_id=first.customer_external_id,
        ),
        status=first.status,
        ordered_at=first.ordered_at,
        currency=first.currency,
        items=[
            OrderItemInput(
                sku=line.sku,
                quantity=line.quantity,
                unit_price=line.unit_price,
                discount=line.discount_amount,
            )
            for line in lines
        ],
    )


def _apply_product(session: Session, product: ProductInput) -> Outcome:
    """Add a product, or update the one that has the same SKU."""
    existing = find_by_sku(session, product.sku)
    if existing is None:
        create_product(session, product)
        return Outcome.CREATED
    for name, value in product.model_dump().items():
        setattr(existing, name, value)
    return Outcome.UPDATED


def _apply_customer(session: Session, customer: CustomerInput) -> Outcome:
    """Add a customer unless exact identifiers show they already exist."""
    match = resolve_customer(session, IMPORT_PROVIDER, customer)
    return Outcome.CREATED if match.reason == "new" else Outcome.UPDATED


def _apply_stock(session: Session, row: StockRow) -> Outcome:
    """Set the shelf to what was counted."""
    product = products_by_sku(session, [row.sku])[row.sku]
    outcome = Outcome.UPDATED if product.stock else Outcome.CREATED
    record_count(session, product, row)
    return outcome


@dataclass(frozen=True)
class ImportKind[RowModel: BaseModel, Record: BaseModel]:
    """Everything the import service needs to know about one kind of file."""

    row_model: type[RowModel]
    record_model: type[Record]
    group_key: Callable[[RowModel], object]
    build: Callable[[list[RowModel]], Record]
    apply: Callable[[Session, Record], Outcome]


def _single(rows: list[BaseModel]) -> BaseModel:
    """Use a row as the record, for files with one record per row."""
    return rows[-1]


KINDS: dict[str, ImportKind] = {
    "products": ImportKind(ProductInput, ProductInput, lambda r: r.sku, _single, _apply_product),
    "customers": ImportKind(CustomerInput, CustomerInput, id, _single, _apply_customer),
    "stock": ImportKind(StockRow, StockRow, lambda r: r.sku, _single, _apply_stock),
    "orders": ImportKind(OrderRow, OrderInput, _order_key, _order_from_lines, record_order),
}


def get_kind(name: str) -> ImportKind:
    """Return the description of a kind of import."""
    if name not in KINDS:
        raise NotFoundError("import_kind_not_found", f"Choose one of: {', '.join(KINDS)}.")
    return KINDS[name]


def group_rows[Item](rows: Iterable[Item], key: Callable[[Item], object]) -> list[list[Item]]:
    """Gather rows that share a key, keeping the order in which keys first appear."""
    first_seen: dict[object, int] = {}
    ranked = [(first_seen.setdefault(key(row), len(first_seen)), row) for row in rows]
    ranked.sort(key=lambda pair: pair[0])
    return [[row for _, row in group] for _, group in groupby(ranked, key=lambda pair: pair[0])]
