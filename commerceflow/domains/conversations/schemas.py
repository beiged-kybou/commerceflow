"""The canonical message, and how conversations are shown to staff."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict

from commerceflow.domains.customers.schemas import CustomerRef
from commerceflow.domains.fields import OptionalText, Phone, ShortText
from commerceflow.models import ConversationStatus, Direction


class MessageInput(BaseModel):
    """A message from an outside channel, already mapped to our vocabulary."""

    channel: ShortText
    contact_id: ShortText
    contact_name: OptionalText = None
    contact_phone: Phone = None
    direction: Direction
    text: str
    sent_at: AwareDatetime


class ConversationStatusChange(BaseModel):
    """A request to close or reopen a conversation."""

    status: ConversationStatus


class NewContact(BaseModel):
    """The name under which to save the person as a customer."""

    name: ShortText


class LeadFromConversation(BaseModel):
    """What the person wants, in a few words."""

    title: ShortText
    activation_id: str | None = None


class MessageView(BaseModel):
    """One message as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    direction: Direction
    text: str
    sent_at: datetime


class ConversationView(BaseModel):
    """A conversation as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    channel: str
    contact_name: str | None
    customer: CustomerRef | None
    lead_id: str | None
    status: ConversationStatus
    last_message_at: datetime
    messages: list[MessageView]
