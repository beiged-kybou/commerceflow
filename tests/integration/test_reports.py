"""Management figures agree with the orders behind them."""

import io
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from random import Random

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.domains.payments.settlement import settle
from commerceflow.domains.reports.schemas import ReportFilter
from commerceflow.domains.reports.service import build_summary
from commerceflow.models import Order, Role
from commerceflow.seed.generator import SeedSize, seed_business
from tests.conftest import Headers

NOW = datetime(2026, 12, 24, 6, tzinfo=UTC)
PERIOD = ReportFilter(currency="BDT", start=date(2026, 9, 1), end=date(2026, 12, 24))
NOT_COUNTED = {"draft", "cancelled", "returned"}


def seed_small_shop(session: Session) -> None:
    """Generate a small demo business."""
    seed_business(session, Random(1), SeedSize(customers=10, orders=40, leads=4, tasks=4), NOW)
    session.commit()


def test_summary_reconciles_with_orders(session: Session) -> None:
    seed_small_shop(session)
    summary = build_summary(session, PERIOD)
    counted = [o for o in session.scalars(select(Order)).unique() if o.status not in NOT_COUNTED]
    net_sales = sum((order.subtotal for order in counted), Decimal(0))
    assert (summary.totals.orders, summary.totals.net_sales) == (len(counted), net_sales)
    assert sum(day.net_sales for day in summary.daily) == net_sales
    assert sum(channel.net_sales for channel in summary.channels) == net_sales


def test_cash_reconciles_with_payments(session: Session) -> None:
    seed_small_shop(session)
    summary = build_summary(session, PERIOD)
    orders = session.scalars(select(Order)).unique().all()
    moved = [payment for order in orders for payment in order.payments]
    kept = sum((p.amount if p.kind == "payment" else -p.amount for p in moved), Decimal(0))
    due = sum((settle(o.status, o.grand_total, o.payments).due for o in orders), Decimal(0))
    assert (summary.cash_and_delivery.received, summary.cash_and_delivery.due) == (kept, due)


def test_empty_period_gives_zeros(session: Session) -> None:
    summary = build_summary(session, PERIOD)
    assert (summary.totals.orders, summary.totals.net_sales) == (0, 0)


def test_downloads(
    client: TestClient, session: Session, sign_in: Callable[[Role], Headers]
) -> None:
    seed_small_shop(session)
    headers = sign_in(Role.MANAGER)
    workbook = client.get("/api/v1/reports/summary.xlsx", headers=headers).content
    assert "Daily sales" in load_workbook(io.BytesIO(workbook)).sheetnames
    lines = client.get("/api/v1/reports/order-lines.csv", headers=headers).text
    assert "@" not in lines
    assert lines.count("\n") > 40


def test_metrics_include_database_figures(client: TestClient, session: Session) -> None:
    seed_small_shop(session)
    client.get("/health/ready")
    metrics = client.get("/metrics").text
    assert 'commerceflow_orders{status="delivered"}' in metrics
    assert 'route="/health/ready"' in metrics
