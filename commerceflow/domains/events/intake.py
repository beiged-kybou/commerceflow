"""Accepts webhooks: verify, store once, answer quickly."""

from collections.abc import Mapping

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from commerceflow.connectors.base import Connector, ProviderEvent
from commerceflow.core.errors import AuthenticationError, DomainError
from commerceflow.models import SourceEvent


def read_event(connector: Connector, headers: Mapping[str, str], body: bytes) -> ProviderEvent:
    """Return the event inside a request whose signature is genuine."""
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
