"""Management figures and downloads."""

from datetime import date, datetime, timedelta
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Response

from commerceflow.api.dependencies import CurrentUser, ManagerUser, SessionDep
from commerceflow.api.envelope import Envelope, wrap
from commerceflow.core.config import get_settings
from commerceflow.core.errors import DomainError
from commerceflow.domains.reports import files, service
from commerceflow.domains.reports.schemas import ReportFilter, Summary

router = APIRouter(prefix="/reports", tags=["reports"])

DEFAULT_PERIOD_DAYS = 30
MAX_PERIOD_DAYS = 366
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
ORDER_LINE_COLUMNS = [
    "source",
    "external_order_id",
    "ordered_at",
    "customer_external_id",
    "currency",
    "status",
    "sku",
    "product_name",
    "quantity",
    "unit_price",
    "discount_amount",
]


def read_filter(
    currency: Annotated[str, Query(pattern="^[A-Z]{3}$")] = "BDT",
    start: date | None = None,
    end: date | None = None,
) -> ReportFilter:
    """Build the report filter; without dates it covers the last 30 days."""
    last_day = end or datetime.now(ZoneInfo(get_settings().app_timezone)).date()
    first_day = start or last_day - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
    if not 0 <= (last_day - first_day).days < MAX_PERIOD_DAYS:
        raise DomainError("invalid_period", "Choose a period between 1 day and 1 year.")
    return ReportFilter(currency=currency, start=first_day, end=last_day)


FilterDep = Annotated[ReportFilter, Depends(read_filter)]


@router.get("/summary", response_model=Envelope[Summary])
def read_summary(session: SessionDep, _: CurrentUser, report: FilterDep) -> dict[str, Any]:
    """Return the management summary."""
    return wrap(service.build_summary(session, report))


@router.get("/summary.xlsx")
def download_summary(session: SessionDep, _: CurrentUser, report: FilterDep) -> Response:
    """Download the management summary as an Excel workbook."""
    workbook = files.summary_workbook(service.build_summary(session, report))
    return Response(workbook, media_type=XLSX_MEDIA_TYPE)


@router.get("/order-lines.csv")
def download_order_lines(session: SessionDep, _: ManagerUser) -> Response:
    """Download all order lines for the Intelligence Lab."""
    return Response(
        files.to_csv(service.order_lines(session), ORDER_LINE_COLUMNS), media_type="text/csv"
    )
