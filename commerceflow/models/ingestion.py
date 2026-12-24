"""Records of everything that arrives from outside: webhook events and file imports."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key, utc_now


class EventStatus(StrEnum):
    """Where an inbound event is in its life."""

    PENDING = "pending"
    PROCESSED = "processed"
    QUARANTINED = "quarantined"


class ImportStatus(StrEnum):
    """Whether an uploaded file has been applied to live data."""

    PREVIEWED = "previewed"
    COMMITTED = "committed"


class SourceEvent(Base):
    """An inbound webhook. This table is both the event ledger and the work queue."""

    __tablename__ = "source_events"
    __table_args__ = (
        UniqueConstraint("provider", "external_event_id"),
        Index("ix_source_events_queue", "status", "next_attempt_at"),
    )

    id: Mapped[str] = primary_key("evt")
    provider: Mapped[str]
    external_event_id: Mapped[str]
    event_type: Mapped[str]
    payload: Mapped[dict[str, Any]]
    status: Mapped[str] = mapped_column(default=EventStatus.PENDING)
    attempts: Mapped[int] = mapped_column(default=0)
    duplicate_count: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(default=utc_now)
    processed_at: Mapped[datetime | None]
    error_code: Mapped[str | None]
    error_message: Mapped[str | None]


class ImportJob(Base):
    """An uploaded file, held in staging until someone commits it."""

    __tablename__ = "import_jobs"

    id: Mapped[str] = primary_key("imp")
    kind: Mapped[str]
    filename: Mapped[str]
    status: Mapped[str] = mapped_column(default=ImportStatus.PREVIEWED)
    row_count: Mapped[int]
    new_count: Mapped[int]
    update_count: Mapped[int]
    rejected_count: Mapped[int]
    records: Mapped[list[Any]]
    errors: Mapped[list[Any]]
    committed_at: Mapped[datetime | None]
