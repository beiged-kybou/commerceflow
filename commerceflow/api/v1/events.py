"""Administration of inbound events: inspect, replay, simulate."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from commerceflow.api.dependencies import AdminUser, PagingDep, SessionDep
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.events import processor
from commerceflow.domains.events.schemas import EventView, ScenarioRequest
from commerceflow.domains.events.simulator import run_scenario
from commerceflow.models import EventStatus, SourceEvent

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=Envelope[list[EventView]])
def list_events(
    session: SessionDep, _: AdminUser, paging: PagingDep, status: EventStatus | None = None
) -> dict[str, Any]:
    """List inbound events, newest first."""
    statement = select(SourceEvent).order_by(SourceEvent.created_at.desc(), SourceEvent.id)
    if status:
        statement = statement.where(SourceEvent.status == status)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("/{event_id}/replay", response_model=Envelope[EventView])
def replay_event(event_id: str, session: SessionDep, user: AdminUser) -> dict[str, Any]:
    """Try a quarantined event again."""
    event = get_or_404(session, SourceEvent, event_id)
    processor.replay(session, user, event)
    processor.process_if_inline(session, event)
    return wrap(event)


@router.post("/simulate", response_model=Envelope[dict[str, int]])
def simulate(request: ScenarioRequest, _: AdminUser) -> dict[str, Any]:
    """Send signed test events through the same intake as a real shop."""
    return wrap({"events_sent": run_scenario(request.scenario)})
