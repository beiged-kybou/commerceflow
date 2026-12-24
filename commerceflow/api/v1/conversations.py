"""The inbox: conversations from social channels."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from commerceflow.api.dependencies import PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.audit import service as audit
from commerceflow.domains.conversations import service
from commerceflow.domains.conversations.schemas import (
    ConversationStatusChange,
    ConversationView,
    LeadFromConversation,
    NewContact,
)
from commerceflow.domains.crm.schemas import LeadView
from commerceflow.models import Conversation, ConversationStatus

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=Envelope[list[ConversationView]])
def list_conversations(
    session: SessionDep, _: StaffUser, paging: PagingDep, status: ConversationStatus | None = None
) -> dict[str, Any]:
    """List conversations, the latest message first."""
    statement = select(Conversation).order_by(Conversation.last_message_at.desc(), Conversation.id)
    if status:
        statement = statement.where(Conversation.status == status)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("/{conversation_id}/status", response_model=Envelope[ConversationView])
def change_conversation_status(
    conversation_id: str, change: ConversationStatusChange, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Mark a conversation as handled, or open it again."""
    conversation = get_or_404(session, Conversation, conversation_id)
    audit.update_record(session, user, conversation, {"status": change.status})
    return wrap(conversation)


@router.post("/{conversation_id}/customer", response_model=Envelope[ConversationView])
def save_contact(
    conversation_id: str, details: NewContact, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Save the person as a customer."""
    conversation = get_or_404(session, Conversation, conversation_id)
    service.save_as_customer(session, user, conversation, details)
    return wrap(conversation)


@router.post("/{conversation_id}/lead", status_code=201, response_model=Envelope[LeadView])
def create_lead(
    conversation_id: str, details: LeadFromConversation, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Turn a conversation into a lead."""
    conversation = get_or_404(session, Conversation, conversation_id)
    return wrap(service.create_lead_from(session, user, conversation, details))
