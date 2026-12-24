"""The common shape of every JSON response."""

from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, Field

from commerceflow.core.logging import request_id_var
from commerceflow.db.queries import Page


class Meta(BaseModel):
    """Details about the response itself."""

    request_id: str = Field(default_factory=lambda: request_id_var.get())
    total: int | None = None


class Envelope[Data](BaseModel):
    """A successful response."""

    data: Data
    meta: Meta = Field(default_factory=Meta)


class ErrorDetail(BaseModel):
    """One problem. ``code`` is stable; ``field`` names the input at fault, if any."""

    code: str
    message: str
    field: str | None = None


class ErrorEnvelope(BaseModel):
    """A failed response."""

    errors: Sequence[ErrorDetail]
    meta: Meta = Field(default_factory=Meta)


def wrap(data: Any) -> dict[str, Any]:
    """Put one result in an envelope; the route's response model validates it."""
    return {"data": data}


def wrap_page(page: Page[Any]) -> dict[str, Any]:
    """Put a page of results in an envelope together with the full count."""
    return {"data": page.items, "meta": Meta(total=page.total)}
