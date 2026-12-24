"""Staff accounts and their roles."""

from enum import StrEnum

from sqlalchemy.orm import Mapped, mapped_column

from commerceflow.db.base import Base, primary_key


class Role(StrEnum):
    """What a staff member is responsible for."""

    ADMIN = "admin"
    MANAGER = "manager"
    AGENT = "agent"
    ANALYST = "analyst"


class User(Base):
    """Someone who can sign in."""

    __tablename__ = "users"

    id: Mapped[str] = primary_key("usr")
    email: Mapped[str] = mapped_column(unique=True)
    display_name: Mapped[str]
    role: Mapped[str]
    password_hash: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)
