"""Files incoming messages and turns conversations into customers and leads."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError
from commerceflow.domains.audit import service as audit
from commerceflow.domains.conversations.schemas import (
    LeadFromConversation,
    MessageInput,
    NewContact,
)
from commerceflow.domains.crm.schemas import LeadInput
from commerceflow.domains.crm.service import create_lead
from commerceflow.domains.customers.matching import find_match
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.domains.customers.service import create_customer, link_identifier
from commerceflow.models import (
    Conversation,
    ConversationStatus,
    Customer,
    Direction,
    Lead,
    Message,
    User,
)

UNKNOWN_CONTACT = "Unknown"


def _open_conversation(session: Session, details: MessageInput) -> Conversation:
    """Return the locked conversation with this contact, starting it when it is new."""
    key = {"channel": details.channel, "contact_id": details.contact_id}
    session.execute(
        insert(Conversation)
        .values(**key, last_message_at=details.sent_at)
        .on_conflict_do_nothing(index_elements=list(key))
    )
    return session.scalars(
        select(Conversation).filter_by(**key).with_for_update(of=Conversation)
    ).one()


def _known_customer(session: Session, details: MessageInput) -> Customer | None:
    """Find the sender by an exact id or phone number, never by name."""
    contact = CustomerInput(
        name=details.contact_name or UNKNOWN_CONTACT,
        phone=details.contact_phone,
        external_id=details.contact_id,
    )
    match = find_match(session, details.channel, contact)
    return match.customer if match else None


def record_message(session: Session, details: MessageInput) -> Conversation:
    """Add a message to its conversation and return it. A new question reopens a handled one."""
    conversation = _open_conversation(session, details)
    session.add(
        Message(
            conversation_id=conversation.id,
            direction=details.direction,
            text=details.text,
            sent_at=details.sent_at,
        )
    )
    conversation.contact_name = details.contact_name or conversation.contact_name
    conversation.last_message_at = max(conversation.last_message_at, details.sent_at)
    conversation.customer = conversation.customer or _known_customer(session, details)
    if details.direction is Direction.INBOUND:
        conversation.status = ConversationStatus.OPEN
    session.flush()
    return conversation


def save_as_customer(
    session: Session, actor: User, conversation: Conversation, details: NewContact
) -> None:
    """Create a customer for the contact, so that later messages are recognised."""
    if conversation.customer:
        raise ConflictError("already_a_customer", "This person is already a customer.")
    customer = create_customer(session, CustomerInput(name=details.name))
    link_identifier(session, customer, conversation.channel, conversation.contact_id)
    audit.update_record(session, actor, conversation, {"customer_id": customer.id})
    conversation.customer = customer


def create_lead_from(
    session: Session, actor: User, conversation: Conversation, details: LeadFromConversation
) -> Lead:
    """Turn a conversation into a lead and remember which one."""
    if conversation.lead_id:
        raise ConflictError("already_a_lead", "This conversation already became a lead.")
    lead = create_lead(
        session,
        LeadInput(
            title=details.title,
            source=conversation.channel,
            customer_id=conversation.customer_id,
            activation_id=details.activation_id,
        ),
    )
    audit.update_record(session, actor, conversation, {"lead_id": lead.id})
    return lead
