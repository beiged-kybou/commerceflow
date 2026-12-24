"""Order status moves and line validation."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from commerceflow.domains.orders.schemas import OrderItemInput
from commerceflow.domains.orders.status import can_reach, can_step
from commerceflow.models import OrderStatus as S


def test_staff_move_one_step_at_a_time() -> None:
    assert can_step(S.DRAFT, S.CONFIRMED)
    assert not can_step(S.DRAFT, S.DELIVERED)


def test_channels_may_skip_forward_but_never_back() -> None:
    assert can_reach(S.DRAFT, S.DELIVERED)
    assert not can_reach(S.RETURNED, S.PROCESSING)


def test_discount_cannot_exceed_line_value() -> None:
    with pytest.raises(ValidationError):
        OrderItemInput(sku="A", quantity=1, unit_price=Decimal(10), discount=Decimal(11))
