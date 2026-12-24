"""Customer records."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import or_, select

from commerceflow.api.dependencies import PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.audit import service as audit
from commerceflow.domains.customers import service
from commerceflow.domains.customers.schemas import CustomerChanges, CustomerInput, CustomerView
from commerceflow.models import Customer

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=Envelope[list[CustomerView]])
def list_customers(
    session: SessionDep, _: StaffUser, paging: PagingDep, search: str = ""
) -> dict[str, Any]:
    """List customers, newest first, optionally by part of a name or email."""
    statement = select(Customer).order_by(Customer.created_at.desc(), Customer.id)
    if search:
        statement = statement.where(
            or_(
                Customer.name.icontains(search, autoescape=True),
                Customer.email.icontains(search, autoescape=True),
            )
        )
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[CustomerView])
def create_customer(details: CustomerInput, session: SessionDep, _: StaffUser) -> dict[str, Any]:
    """Add a customer."""
    return wrap(service.create_customer(session, details))


@router.patch("/{customer_id}", response_model=Envelope[CustomerView])
def edit_customer(
    customer_id: str, changes: CustomerChanges, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Change some fields of a customer."""
    customer = get_or_404(session, Customer, customer_id)
    audit.update_record(session, user, customer, changes.model_dump(exclude_unset=True))
    return wrap(customer)
