"""What an import looks like to staff."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from commerceflow.models import ImportStatus


class RowError(BaseModel):
    """A problem in the file and where to find it. Row 1 is the heading row."""

    row: int
    field: str
    code: str
    message: str


class ImportView(BaseModel):
    """An import with its counts and problems."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    filename: str
    status: ImportStatus
    row_count: int
    new_count: int
    update_count: int
    rejected_count: int
    errors: list[RowError]
    created_at: datetime
    committed_at: datetime | None
