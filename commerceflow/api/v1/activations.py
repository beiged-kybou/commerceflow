"""Campaigns, fairs and what came of them."""

from typing import Any

from fastapi import APIRouter

from commerceflow.api.dependencies import ManagerUser, PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404
from commerceflow.domains.activations import service
from commerceflow.domains.activations.schemas import (
    ActivationChanges,
    ActivationInput,
    ActivationView,
)
from commerceflow.domains.audit import service as audit
from commerceflow.models import Activation

router = APIRouter(prefix="/activations", tags=["activations"])


@router.get("", response_model=Envelope[list[ActivationView]])
def list_activations(session: SessionDep, _: StaffUser, paging: PagingDep) -> dict[str, Any]:
    """List activations with their results, the latest first."""
    return wrap_page(service.list_activations(session, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[ActivationView])
def create_activation(
    details: ActivationInput, session: SessionDep, _: ManagerUser
) -> dict[str, Any]:
    """Plan an activation."""
    activation = service.create_activation(session, details)
    return wrap(service.view_activation(session, activation))


@router.patch("/{activation_id}", response_model=Envelope[ActivationView])
def edit_activation(
    activation_id: str, changes: ActivationChanges, session: SessionDep, user: ManagerUser
) -> dict[str, Any]:
    """Change some fields, such as the stage or the money spent."""
    activation = get_or_404(session, Activation, activation_id)
    audit.update_record(session, user, activation, changes.model_dump(exclude_none=True))
    return wrap(service.view_activation(session, activation))
