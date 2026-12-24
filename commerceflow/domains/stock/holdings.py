"""Says what an order holds in each status. Every stock change follows from this."""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from commerceflow.models import OrderItem
from commerceflow.models import OrderStatus as S

Quantities = Mapping[str, int]

SETS_ASIDE = {S.CONFIRMED, S.PROCESSING}
HAS_LEFT = {S.SHIPPED, S.DELIVERED}


@dataclass(frozen=True)
class Holding:
    """Product quantities that an order has set aside, or that already left the shelf."""

    reserved: Quantities = field(default_factory=Counter)
    shipped: Quantities = field(default_factory=Counter)


NOTHING = Holding()


def holding_of(status: str, items: Iterable[OrderItem]) -> Holding:
    """Return what an order with these lines holds in this status."""
    quantities: Counter[str] = Counter()
    for item in items:
        quantities[item.product.id] += item.quantity
    if status in SETS_ASIDE:
        return Holding(reserved=quantities)
    return Holding(shipped=quantities) if status in HAS_LEFT else NOTHING


def difference(after: Quantities, before: Quantities) -> dict[str, int]:
    """Return the change per product, leaving out products that did not change."""
    changes = {key: after.get(key, 0) - before.get(key, 0) for key in {*after, *before}}
    return {key: change for key, change in changes.items() if change}
