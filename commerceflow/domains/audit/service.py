"""Writes audit entries and applies edits so that no change goes unrecorded."""

from typing import Any

from pydantic_core import to_jsonable_python
from sqlalchemy.orm import Session

from commerceflow.db.base import Base
from commerceflow.models import AuditLog, User


def record(
    session: Session,
    actor: User,
    action: str,
    entity: Any,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> None:
    """Add one audit entry about a database record."""
    session.add(
        AuditLog(
            actor_id=actor.id,
            action=action,
            entity_type=entity.__tablename__,
            entity_id=entity.id,
            before=to_jsonable_python(before or {}),
            after=to_jsonable_python(after or {}),
        )
    )


def update_record(session: Session, actor: User, entity: Base, changes: dict[str, Any]) -> None:
    """Set new values on a record and audit only the fields that really changed."""
    changed = {name: value for name, value in changes.items() if getattr(entity, name) != value}
    if not changed:
        return
    before = {name: getattr(entity, name) for name in changed}
    for name, value in changed.items():
        setattr(entity, name, value)
    record(session, actor, "update", entity, before, changed)
