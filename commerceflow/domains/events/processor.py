"""Turns stored events into orders and messages. Shared by the worker and by inline processing.

An event stays row-locked in one transaction while it is processed. If the process
dies, the transaction rolls back and the event is simply pending again.
"""

import logging
from datetime import timedelta
from itertools import takewhile

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.connectors.base import CanonicalRecord
from commerceflow.connectors.registry import get_connector
from commerceflow.core.config import get_settings
from commerceflow.core.errors import ConflictError, DomainError
from commerceflow.db.base import utc_now
from commerceflow.db.session import new_session
from commerceflow.domains.audit import service as audit
from commerceflow.domains.conversations.schemas import MessageInput
from commerceflow.domains.conversations.service import record_message
from commerceflow.domains.orders.channel import record_order
from commerceflow.models import EventStatus, SourceEvent, User
from commerceflow.observability.metrics import EVENTS_PROCESSED

logger = logging.getLogger(__name__)
RETRY_BASE_SECONDS = 10


def claim_next(session: Session) -> SourceEvent | None:
    """Lock the oldest event that is due; workers skip events locked by others."""
    return session.scalar(
        select(SourceEvent)
        .where(SourceEvent.status == EventStatus.PENDING, SourceEvent.next_attempt_at <= utc_now())
        .order_by(SourceEvent.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )


def _mark_processed(event: SourceEvent) -> None:
    """Close an event that was applied successfully."""
    event.status = EventStatus.PROCESSED
    event.processed_at = utc_now()
    event.error_code = event.error_message = None


def _quarantine(event: SourceEvent, code: str, message: str) -> None:
    """Set an event aside until a person fixes the cause and replays it."""
    event.status = EventStatus.QUARANTINED
    event.error_code, event.error_message = code, message


def _schedule_retry(event: SourceEvent) -> None:
    """Wait longer after every unexpected failure, then give up into quarantine."""
    if event.attempts >= get_settings().max_event_attempts:
        _quarantine(event, "retries_exhausted", "Processing kept failing. See the worker log.")
        return
    delay = RETRY_BASE_SECONDS * 2 ** (event.attempts - 1)
    event.next_attempt_at = utc_now() + timedelta(seconds=delay)


def _describe(error: ValidationError) -> str:
    """Name the invalid fields without repeating their personal values."""
    return "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())


def _record(session: Session, details: CanonicalRecord) -> None:
    """Hand a canonical record to the domain that owns it."""
    if isinstance(details, MessageInput):
        record_message(session, details)
    else:
        record_order(session, details)


def _apply(session: Session, event: SourceEvent) -> None:
    """Record the event in a savepoint, so a failure leaves nothing half done."""
    with session.begin_nested():
        _record(session, get_connector(event.provider).to_record(event.payload))


def process_event(session: Session, event: SourceEvent) -> None:
    """Apply one event and file the result: processed, quarantined or retried."""
    event.attempts += 1
    try:
        _apply(session, event)
        _mark_processed(event)
    except DomainError as error:
        _quarantine(event, error.code, error.message)
    except ValidationError as error:
        _quarantine(event, "invalid_payload", _describe(error))
    except Exception:
        logger.exception("Event %s failed on attempt %s", event.id, event.attempts)
        _schedule_retry(event)
    EVENTS_PROCESSED.labels(event.provider, event.status).inc()


def process_next(session: Session) -> bool:
    """Process one due event. Returns false when there is nothing to do."""
    with session.begin():
        event = claim_next(session)
        if event is None:
            return False
        process_event(session, event)
        return True


def drain_queue(limit: int) -> int:
    """Process up to ``limit`` due events and return how many were handled."""
    with new_session() as session:
        return sum(1 for _ in takewhile(bool, (process_next(session) for _ in range(limit))))


def replay(session: Session, actor: User, event: SourceEvent) -> None:
    """Put a quarantined event back in the queue."""
    if event.status != EventStatus.QUARANTINED:
        raise ConflictError("not_quarantined", "Only quarantined events can be replayed.")
    audit.record(session, actor, "replay", event, before={"error_code": event.error_code})
    event.status = EventStatus.PENDING
    event.attempts = 0
    event.next_attempt_at = utc_now()


def process_if_inline(session: Session, event: SourceEvent) -> None:
    """Process an event straight away on deployments that have no worker."""
    if get_settings().process_events_inline:
        process_event(session, event)
