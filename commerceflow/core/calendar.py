"""What day it is where the business is."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from commerceflow.core.config import get_settings


def today() -> date:
    """Return the current day in the business timezone."""
    return datetime.now(ZoneInfo(get_settings().app_timezone)).date()
