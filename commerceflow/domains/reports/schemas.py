"""The shape of the management summary."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class ReportFilter(BaseModel):
    """The currency and the days a report covers, both days included."""

    currency: str
    start: date
    end: date


class SalesTotals(BaseModel):
    """Headline sales figures for the period."""

    orders: int
    net_sales: Decimal
    average_order_value: Decimal
    repeat_customer_rate: float


class DailySales(BaseModel):
    """Sales on one day; days without sales are present with zeros."""

    day: date
    orders: int
    net_sales: Decimal


class ChannelSales(BaseModel):
    """Sales from one channel."""

    channel: str
    orders: int
    net_sales: Decimal


class OpenWork(BaseModel):
    """Things that need attention now, whatever the period."""

    overdue_tasks: int
    orders_to_ship: int
    quarantined_events: int
    lead_conversion_rate: float


class Summary(BaseModel):
    """The whole management summary."""

    filter: ReportFilter
    generated_at: datetime
    totals: SalesTotals
    daily: list[DailySales]
    channels: list[ChannelSales]
    open_work: OpenWork
