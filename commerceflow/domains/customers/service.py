"""Creates customers and links records from other systems to them."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.domains.customers.matching import CustomerMatch, find_match
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.models import Customer, CustomerIdentifier


def create_customer(session: Session, details: CustomerInput) -> Customer:
    """Add a new customer record."""
    customer = Customer(**details.model_dump(exclude={"external_id"}))
    session.add(customer)
    session.flush()
    return customer


def link_identifier(session: Session, customer: Customer, provider: str, external_id: str) -> None:
    """Remember a provider's id for a customer, unless it is already known."""
    known = session.scalar(
        select(CustomerIdentifier).where(
            CustomerIdentifier.provider == provider, CustomerIdentifier.external_id == external_id
        )
    )
    if known is None:
        session.add(
            CustomerIdentifier(customer_id=customer.id, provider=provider, external_id=external_id)
        )
        session.flush()


def resolve_customer(session: Session, provider: str, details: CustomerInput) -> CustomerMatch:
    """Return the matching customer, creating one when nobody matches."""
    match = find_match(session, provider, details) or CustomerMatch(
        create_customer(session, details), "new"
    )
    if details.external_id:
        link_identifier(session, match.customer, provider, details.external_id)
    return match
