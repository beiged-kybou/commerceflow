"""What callers may send and what they get back for deliveries."""

from datetime import date, datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, computed_field

from commerceflow.core.calendar import today
from commerceflow.domains.fields import OptionalText


class DeliveryDetails(BaseModel):
    """What staff know about a parcel. Fields left out stay as they are."""

    courier: OptionalText = None
    tracking_reference: OptionalText = None
    promised_on: date | None = None


class ChannelDelivery(DeliveryDetails):
    """What a shop reports about a parcel."""

    shipped_at: AwareDatetime | None = None
    delivered_at: AwareDatetime | None = None


class DeliveryView(BaseModel):
    """A parcel as shown to staff."""

    model_config = ConfigDict(from_attributes=True)

    courier: str | None
    tracking_reference: str | None
    promised_on: date | None
    shipped_at: datetime | None
    delivered_at: datetime | None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_overdue(self) -> bool:
        """Whether the promised day has passed without the parcel arriving."""
        return not self.delivered_at and self.promised_on is not None and self.promised_on < today()
