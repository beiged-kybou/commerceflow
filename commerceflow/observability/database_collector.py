"""Business figures read from the database each time Prometheus asks."""

from collections.abc import Iterator

from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import Collector
from sqlalchemy import func, select
from sqlalchemy.orm import InstrumentedAttribute

from commerceflow.db.session import new_session
from commerceflow.models import Conversation, Order, SourceEvent


class DatabaseCollector(Collector):
    """Reports how many events and orders are in each status."""

    def describe(self) -> list[GaugeMetricFamily]:
        """Promise nothing up front, so that starting the app needs no database."""
        return []

    def collect(self) -> Iterator[GaugeMetricFamily]:
        """Yield one gauge per table."""
        yield self._count_by_status("commerceflow_events", "Inbound events", SourceEvent.status)
        yield self._count_by_status("commerceflow_orders", "Orders", Order.status)
        yield self._count_by_status(
            "commerceflow_conversations", "Conversations", Conversation.status
        )

    @staticmethod
    def _count_by_status(
        name: str, description: str, status: InstrumentedAttribute[str]
    ) -> GaugeMetricFamily:
        """Count the rows of a table, grouped by its status column."""
        gauge = GaugeMetricFamily(name, f"{description} by status", labels=["status"])
        with new_session() as session:
            for value, count in session.execute(select(status, func.count()).group_by(status)):
                gauge.add_metric([value], count)
        return gauge
