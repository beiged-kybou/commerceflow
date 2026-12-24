"""The allowed moves between order statuses."""

from commerceflow.models import OrderStatus as S

NEXT_STATUSES: dict[S, frozenset[S]] = {
    S.DRAFT: frozenset({S.CONFIRMED, S.CANCELLED}),
    S.CONFIRMED: frozenset({S.PROCESSING, S.CANCELLED}),
    S.PROCESSING: frozenset({S.SHIPPED, S.CANCELLED}),
    S.SHIPPED: frozenset({S.DELIVERED, S.RETURNED}),
    S.DELIVERED: frozenset({S.RETURNED}),
    S.CANCELLED: frozenset(),
    S.RETURNED: frozenset(),
}


def can_step(current: S, target: S) -> bool:
    """Tell whether staff may move an order directly to the target status."""
    return target in NEXT_STATUSES[current]


def can_reach(current: S, target: S) -> bool:
    """Tell whether the target lies ahead, since channels may skip stages."""
    return current == target or any(can_reach(step, target) for step in NEXT_STATUSES[current])
