"""What callers may send and what they get back for customers."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from commerceflow.domains.fields import Email, OptionalText, Phone, ShortText


class CustomerInput(BaseModel):
    """Customer details from any channel."""

    name: ShortText
    email: Email = None
    phone: Phone = None
    district: OptionalText = None
    external_id: OptionalText = None


class CustomerChanges(BaseModel):
    """Fields staff may edit. Fields left out stay as they are."""

    name: ShortText | None = None
    email: Email = None
    phone: Phone = None
    district: OptionalText = None


class CustomerRef(BaseModel):
    """The part of a customer shown beside other records."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str


class CustomerView(BaseModel):
    """A customer as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str | None
    phone: str | None
    district: str | None
    created_at: datetime
