"""How inbound events are shown to administrators."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from commerceflow.models import EventStatus


class EventView(BaseModel):
    """An event without its payload, which may contain personal details."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    external_event_id: str
    event_type: str
    status: EventStatus
    attempts: int
    duplicate_count: int
    error_code: str | None
    error_message: str | None
    created_at: datetime
    processed_at: datetime | None


class ScenarioRequest(BaseModel):
    """Which test situation to simulate."""

    scenario: Literal["new_order", "duplicate_delivery", "unknown_product", "new_message"]
