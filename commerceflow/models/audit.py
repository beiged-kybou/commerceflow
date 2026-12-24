"""History of who changed what. Rows are only ever added."""

from typing import Any

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key


class AuditLog(Base):
    """One recorded action, with the values before and after it."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = primary_key("aud")
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str]
    entity_type: Mapped[str]
    entity_id: Mapped[str] = mapped_column(index=True)
    before: Mapped[dict[str, Any]]
    after: Mapped[dict[str, Any]]
