"""Query helpers reused by every domain."""

from dataclasses import dataclass

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from commerceflow.core.errors import NotFoundError
from commerceflow.db.base import Base


@dataclass(frozen=True)
class Page[Row]:
    """One slice of a longer list, with the size of the whole list."""

    items: list[Row]
    total: int


def get_or_404[Model: Base](session: Session, model: type[Model], record_id: str) -> Model:
    """Load a record by id or raise a clear not-found error."""
    record = session.get(model, record_id)
    if record is None:
        name = model.__name__.lower()
        raise NotFoundError(f"{name}_not_found", f"No {name} has the id {record_id}.")
    return record


def paginate[Row](session: Session, statement: Select[Row], limit: int, offset: int) -> Page[Row]:
    """Run a query for one page and count the rows it would return in full."""
    total = session.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    rows = session.scalars(statement.limit(limit).offset(offset)).unique().all()
    return Page(items=list(rows), total=total or 0)
