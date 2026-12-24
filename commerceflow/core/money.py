"""Exact decimal money arithmetic. Floats are never used for amounts."""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def to_money(amount: Decimal | int | str) -> Decimal:
    """Round an amount to two decimal places, halves away from zero."""
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def line_total(quantity: int, unit_price: Decimal, discount: Decimal) -> Decimal:
    """Return what one order line costs after its discount."""
    return to_money(quantity * unit_price - discount)


def sum_money(amounts: Iterable[Decimal]) -> Decimal:
    """Add amounts, returning 0.00 for an empty list."""
    return to_money(sum(amounts, ZERO))
