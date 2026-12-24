"""Sales leads."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from commerceflow.api.dependencies import PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.audit import service as audit
from commerceflow.domains.crm import service
from commerceflow.domains.crm.schemas import LeadChanges, LeadInput, LeadView
from commerceflow.models import Lead

router = APIRouter(prefix="/leads", tags=["leads"])


@router.get("", response_model=Envelope[list[LeadView]])
def list_leads(session: SessionDep, _: StaffUser, paging: PagingDep) -> dict[str, Any]:
    """List leads, newest first."""
    statement = select(Lead).order_by(Lead.created_at.desc(), Lead.id)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[LeadView])
def create_lead(details: LeadInput, session: SessionDep, _: StaffUser) -> dict[str, Any]:
    """Add a lead."""
    return wrap(service.create_lead(session, details))


@router.patch("/{lead_id}", response_model=Envelope[LeadView])
def edit_lead(
    lead_id: str, changes: LeadChanges, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Change some fields of a lead, such as its stage."""
    lead = get_or_404(session, Lead, lead_id)
    audit.update_record(session, user, lead, changes.model_dump(exclude_none=True))
    return wrap(lead)
