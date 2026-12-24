"""Accepts webhooks: verify, store once, answer quickly."""

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from commerceflow.connectors.base import Connector, ProviderEvent
from commerceflow.core.config import get_settings
from commerceflow.core.errors import AuthenticationError, DomainError
from commerceflow.db.session import new_session
from commerceflow.domains.events.processor import drain_queue
from commerceflow.models import SourceEvent

# Most events handled within one web request when there is no worker.
INLINE_BATCH_SIZE = 10


def read_events(
    connector: Connector, headers: Mapping[str, str], body: bytes
) -> list[ProviderEvent]:
    """Return the events inside a request whose signature is genuine."""
    if not connector.verify(headers, body):
        raise AuthenticationError("invalid_signature", "The webhook signature does not match.")
    try:
        return connector.parse(headers, body)
    except (KeyError, TypeError, ValueError) as error:
        raise DomainError("malformed_event", "The webhook body could not be read.") from error


def store_event(session: Session, provider: str, event: ProviderEvent) -> SourceEvent:
    """Save an event, or count a repeat when the provider already sent it."""
    event_id = session.scalar(
        insert(SourceEvent)
        .values(
            provider=provider,
            external_event_id=event.external_event_id,
            event_type=event.event_type,
            payload=event.payload,
        )
        .on_conflict_do_update(
            index_elements=["provider", "external_event_id"],
            set_={"duplicate_count": SourceEvent.duplicate_count + 1},
        )
        .returning(SourceEvent.id)
    )
    return session.scalars(select(SourceEvent).where(SourceEvent.id == event_id)).one()


def receive_webhook(connector: Connector, headers: Mapping[str, str], body: bytes) -> None:
    """Store a webhook in its own transaction, then process it if no worker will."""
    events = read_events(connector, headers, body)
    with new_session() as session, session.begin():
        for event in events:
            store_event(session, connector.name, event)
    if get_settings().process_events_inline:
        drain_queue(INLINE_BATCH_SIZE)
