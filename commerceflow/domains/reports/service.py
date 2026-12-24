"""Runs the report queries and assembles the summary."""

from collections.abc import Iterator
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from commerceflow.core.calendar import today
from commerceflow.db.base import utc_now
from commerceflow.domains.reports import queries
from commerceflow.domains.reports.schemas import (
    CashAndDelivery,
    ChannelSales,
    DailySales,
    OpenWork,
    ReportFilter,
    SalesTotals,
    Summary,
)


def _rows(
    session: Session, sql: str, parameters: dict[str, Any] | None = None
) -> Iterator[dict[str, Any]]:
    """Run a query and yield each row as a dictionary."""
    return (dict(row) for row in session.execute(text(sql), parameters or {}).mappings())


def build_summary(session: Session, report_filter: ReportFilter) -> Summary:
    """Collect every figure of the management summary."""
    period = report_filter.model_dump()
    return Summary(
        filter=report_filter,
        generated_at=utc_now(),
        totals=SalesTotals(**next(_rows(session, queries.TOTALS, period))),
        cash_and_delivery=CashAndDelivery(
            **next(_rows(session, queries.CASH_AND_DELIVERY, period))
        ),
        daily=[DailySales(**row) for row in _rows(session, queries.DAILY, period)],
        channels=[ChannelSales(**row) for row in _rows(session, queries.CHANNELS, period)],
        open_work=OpenWork(**next(_rows(session, queries.OPEN_WORK, {"today": today()}))),
    )


def order_lines(session: Session) -> list[dict[str, Any]]:
    """Return every order line in the format the Intelligence Lab imports."""
    return list(_rows(session, queries.ORDER_LINES))
