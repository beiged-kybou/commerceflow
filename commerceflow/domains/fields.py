"""Validated field types shared by the input schemas of every domain."""

from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints

from commerceflow.core.contacts import normalize_email, normalize_phone


def _require_valid_phone(phone: str | None) -> str | None:
    """Normalize a phone number, rejecting text that is not one."""
    if not (phone or "").strip():
        return None
    normalized = normalize_phone(phone)
    if normalized is None:
        raise ValueError("Use an international number such as +8801712345678.")
    return normalized


def _blank_to_none(value: object) -> object:
    """Treat an empty spreadsheet cell as a missing value."""
    return None if isinstance(value, str) and not value.strip() else value


ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
OptionalText = Annotated[ShortText | None, BeforeValidator(_blank_to_none)]
CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
MoneyAmount = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)]
Email = Annotated[str | None, AfterValidator(normalize_email)]
Phone = Annotated[str | None, AfterValidator(_require_valid_phone)]
