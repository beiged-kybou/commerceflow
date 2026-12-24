"""Finds an existing customer by exact identifiers. Names are never used to match."""

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session

from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.models import Customer, CustomerIdentifier


@dataclass(frozen=True)
class CustomerMatch:
    """The customer chosen for a record, and why."""

    customer: Customer
    reason: str


def _find_by_external_id(session: Session, provider: str, external_id: str) -> Customer | None:
    """Look up the customer that a provider already knows by this id."""
    return session.scalar(
        select(Customer)
        .join(CustomerIdentifier)
        .where(
            CustomerIdentifier.provider == provider, CustomerIdentifier.external_id == external_id
        )
    )


def _find_only(session: Session, condition: ColumnElement[bool]) -> Customer | None:
    """Return the customer meeting a condition, or ``None`` if zero or several do."""
    matches = session.scalars(select(Customer).where(condition).limit(2)).all()
    return matches[0] if len(matches) == 1 else None


def find_match(session: Session, provider: str, details: CustomerInput) -> CustomerMatch | None:
    """Try the strongest identifier first and stop at the first single match."""
    attempts: list[tuple[str, str | None, Callable[[str], Customer | None]]] = [
        ("external_id", details.external_id, lambda v: _find_by_external_id(session, provider, v)),
        ("phone", details.phone, lambda v: _find_only(session, Customer.phone == v)),
        ("email", details.email, lambda v: _find_only(session, Customer.email == v)),
    ]
    for reason, value, find in attempts:
        customer = find(value) if value else None
        if customer:
            return CustomerMatch(customer, reason)
    return None
