"""The contract every connector fulfils."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from commerceflow.domains.conversations.schemas import MessageInput
from commerceflow.domains.orders.schemas import OrderInput

CanonicalRecord = OrderInput | MessageInput


@dataclass(frozen=True)
class ProviderEvent:
    """A verified message from a provider, not yet interpreted."""

    external_event_id: str
    event_type: str
    payload: dict[str, Any]


class Connector(Protocol):
    """Translates one provider's messages into canonical records."""

    name: str

    def is_ping(self, body: bytes) -> bool:
        """Tell whether this is only a connection test that carries no data."""
        ...

    def verify(self, headers: Mapping[str, str], body: bytes) -> bool:
        """Check the provider's signature."""
        ...

    def parse(self, headers: Mapping[str, str], body: bytes) -> list[ProviderEvent]:
        """Read the events in a request: their ids, types and payloads."""
        ...

    def to_record(self, payload: dict[str, Any]) -> CanonicalRecord:
        """Map the provider's fields to the canonical order or message."""
        ...
