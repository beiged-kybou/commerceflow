"""The allowed moves between order statuses, the usual next step first."""

from commerceflow.models import OrderStatus as S

NEXT_STATUSES: dict[S, tuple[S, ...]] = {
    S.DRAFT: (S.CONFIRMED, S.CANCELLED),
    S.CONFIRMED: (S.PROCESSING, S.CANCELLED),
    S.PROCESSING: (S.SHIPPED, S.CANCELLED),
    S.SHIPPED: (S.DELIVERED, S.RETURNED),
    S.DELIVERED: (S.RETURNED,),
    S.CANCELLED: (),
    S.RETURNED: (),
}


def can_step(current: S, target: S) -> bool:
    """Tell whether staff may move an order directly to the target status."""
    return target in NEXT_STATUSES[current]


def can_reach(current: S, target: S) -> bool:
    """Tell whether the target lies ahead, since channels may skip stages."""
    return current == target or any(can_reach(step, target) for step in NEXT_STATUSES[current])
