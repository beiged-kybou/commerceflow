"""Declarative base plus the columns every table shares."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any

from sqlalchemy import DateTime, MetaData, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Predictable constraint names let migrations drop or alter them safely.
CONSTRAINT_NAMES = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}

Money = Annotated[Decimal, mapped_column(Numeric(14, 2))]


def utc_now() -> datetime:
    """Return the current time with its timezone attached."""
    return datetime.now(UTC)


def id_factory(prefix: str) -> Callable[[], str]:
    """Return a function that creates readable ids such as ``ord_1f0c...``."""
    return lambda: f"{prefix}_{uuid.uuid4().hex}"


def primary_key(prefix: str) -> Mapped[str]:
    """Declare a primary key column whose ids start with ``prefix``."""
    return mapped_column(String(40), primary_key=True, default=id_factory(prefix))


class Base(DeclarativeBase):
    """Parent of every table."""

    metadata = MetaData(naming_convention=CONSTRAINT_NAMES)
    type_annotation_map = {
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
        list[Any]: JSONB,
    }

    created_at: Mapped[datetime] = mapped_column(default=utc_now)
