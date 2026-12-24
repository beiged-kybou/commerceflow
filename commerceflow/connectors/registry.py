"""Lists the available connectors. Add a new provider here and nowhere else."""

from commerceflow.connectors.base import Connector
from commerceflow.connectors.meta import MetaConnector
from commerceflow.connectors.simulated import SimulatedConnector
from commerceflow.connectors.woocommerce import WooCommerceConnector
from commerceflow.core.errors import NotFoundError

CONNECTORS: dict[str, Connector] = {
    connector.name: connector
    for connector in (SimulatedConnector(), WooCommerceConnector(), MetaConnector())
}


def get_connector(provider: str) -> Connector:
    """Return the connector for a provider name."""
    if provider not in CONNECTORS:
        raise NotFoundError("provider_not_found", f"There is no connector called {provider}.")
    return CONNECTORS[provider]
