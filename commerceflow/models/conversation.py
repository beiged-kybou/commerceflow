"""Chats with people who write to the business on a social channel."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from commerceflow.db.base import Base, primary_key
from commerceflow.models.customer import Customer


class ConversationStatus(StrEnum):
    """Whether someone still has to look at a conversation."""

    OPEN = "open"
    HANDLED = "handled"


class Direction(StrEnum):
    """Who wrote a message."""

    INBOUND = "inbound"
    OUTBOUND = "outbound"


class Conversation(Base):
    """Everything one person wrote on one channel. The customer is known or left empty."""

    __tablename__ = "conversations"
    __table_args__ = (UniqueConstraint("channel", "contact_id"),)

    id: Mapped[str] = primary_key("cnv")
    channel: Mapped[str] = mapped_column(index=True)
    contact_id: Mapped[str]
    contact_name: Mapped[str | None]
    customer_id: Mapped[str | None] = mapped_column(ForeignKey("customers.id"), index=True)
    lead_id: Mapped[str | None] = mapped_column(ForeignKey("leads.id"))
    status: Mapped[str] = mapped_column(default=ConversationStatus.OPEN, index=True)
    last_message_at: Mapped[datetime] = mapped_column(index=True)

    customer: Mapped[Customer | None] = relationship(lazy="joined")
    messages: Mapped[list["Message"]] = relationship(
        lazy="selectin", order_by="Message.sent_at, Message.id"
    )


class Message(Base):
    """One message in a conversation."""

    __tablename__ = "messages"

    id: Mapped[str] = primary_key("msg")
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    direction: Mapped[str]
    text: Mapped[str]
    sent_at: Mapped[datetime]
