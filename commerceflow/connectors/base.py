"""The contract every connector fulfils."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from commerceflow.domains.orders.schemas import OrderInput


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

    def parse(self, headers: Mapping[str, str], body: bytes) -> ProviderEvent:
        """Read the event id, the event type and the payload."""
        ...

    def to_order(self, payload: dict[str, Any]) -> OrderInput:
        """Map the provider's order fields to the canonical order."""
        ...
