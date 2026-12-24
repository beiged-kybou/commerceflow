"""What is due, paid and refundable."""

from decimal import Decimal
from types import SimpleNamespace

import pytest

from commerceflow.domains.payments.settlement import settle


def moved(*amounts: int) -> list[SimpleNamespace]:
    """Turn 100 into a payment of 100 and -40 into a refund of 40."""
    return [
        SimpleNamespace(kind="payment" if n > 0 else "refund", amount=Decimal(abs(n)))
        for n in amounts
    ]


@pytest.mark.parametrize(
    ("order_status", "amounts", "expected"),
    [
        ("confirmed", (), ("unpaid", 100, 0)),
        ("confirmed", (40,), ("partly_paid", 60, 40)),
        ("delivered", (40, 60), ("paid", 0, 100)),
        ("delivered", (100, -30), ("paid", 0, 70)),
        ("returned", (100, -100), ("refunded", 0, 0)),
        ("cancelled", (), ("unpaid", 0, 0)),
    ],
)
def test_settlement(
    order_status: str, amounts: tuple[int, ...], expected: tuple[str, int, int]
) -> None:
    result = settle(order_status, Decimal(100), moved(*amounts))
    assert (result.status, result.due, result.refundable) == expected
