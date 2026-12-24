"""Previews an upload with a real dry run, then applies it on request.

The preview runs the same code as the commit and rolls it back. The counts and
errors shown beforehand are therefore what the commit will do.
"""

from collections import Counter
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from commerceflow.core.errors import ConflictError, DomainError
from commerceflow.db.base import utc_now
from commerceflow.domains.audit import service as audit
from commerceflow.domains.imports.kinds import ImportKind, get_kind, group_rows
from commerceflow.domains.imports.reader import Row, read_rows
from commerceflow.domains.imports.schemas import RowError
from commerceflow.domains.orders.service import Outcome
from commerceflow.models import ImportJob, ImportStatus, User

FIRST_DATA_ROW = 2


@dataclass(frozen=True)
class NumberedRow:
    """A validated row that remembers its place in the file."""

    number: int
    data: BaseModel


@dataclass
class DryRun:
    """What would happen if the file were committed."""

    accepted: list[BaseModel] = field(default_factory=list)
    outcomes: Counter[Outcome] = field(default_factory=Counter)
    errors: list[RowError] = field(default_factory=list)


def _row_errors(number: int, error: ValidationError) -> list[RowError]:
    """Convert validation problems into rows for the error report."""
    return [
        RowError(
            row=number,
            field=".".join(map(str, problem["loc"])),
            code=problem["type"],
            message=problem["msg"],
        )
        for problem in error.errors()
    ]


def validate_rows(kind: ImportKind, rows: list[Row]) -> tuple[list[NumberedRow], list[RowError]]:
    """Check every row by itself, separating good rows from problems."""
    valid: list[NumberedRow] = []
    errors: list[RowError] = []
    for number, row in enumerate(rows, start=FIRST_DATA_ROW):
        try:
            valid.append(NumberedRow(number, kind.row_model.model_validate(row)))
        except ValidationError as error:
            errors.extend(_row_errors(number, error))
    return valid, errors


def _try_group(session: Session, kind: ImportKind, group: list[NumberedRow], run: DryRun) -> None:
    """Try one record in a savepoint and note its outcome or its error."""
    number = group[0].number
    try:
        with session.begin_nested():
            record = kind.build([row.data for row in group])
            outcome = kind.apply(session, record)
            session.flush()
        run.accepted.append(record)
        run.outcomes[outcome] += 1
    except ValidationError as error:
        run.errors.extend(_row_errors(number, error))
    except DomainError as error:
        run.errors.append(RowError(row=number, field="", code=error.code, message=error.message))


def dry_run(session: Session, kind: ImportKind, rows: list[NumberedRow]) -> DryRun:
    """Apply every record, note the results, then undo all of it."""
    run = DryRun()
    trial = session.begin_nested()
    for group in group_rows(rows, lambda row: kind.group_key(row.data)):
        _try_group(session, kind, group, run)
    trial.rollback()
    return run


def _without_broken_groups(
    kind: ImportKind, rows: list[Row], valid: list[NumberedRow], errors: list[RowError]
) -> list[NumberedRow]:
    """Drop good order lines whose order also has a bad line, so none is half imported."""
    if kind is not get_kind("orders"):
        return valid
    broken = {rows[error.row - FIRST_DATA_ROW].get("external_order_id") for error in errors}
    return [row for row in valid if getattr(row.data, "external_order_id", None) not in broken]


def preview_import(session: Session, kind_name: str, filename: str, content: bytes) -> ImportJob:
    """Stage an upload and report what committing it would do."""
    kind = get_kind(kind_name)
    rows = read_rows(filename, content)
    valid, errors = validate_rows(kind, rows)
    complete = _without_broken_groups(kind, rows, valid, errors)
    run = dry_run(session, kind, complete)
    all_errors = errors + run.errors
    job = ImportJob(
        kind=kind_name,
        filename=filename,
        row_count=len(rows),
        new_count=run.outcomes[Outcome.CREATED],
        update_count=run.outcomes[Outcome.UPDATED],
        rejected_count=len({error.row for error in all_errors}),
        records=[record.model_dump(mode="json") for record in run.accepted],
        errors=[error.model_dump() for error in all_errors],
    )
    session.add(job)
    session.flush()
    return job


def commit_import(session: Session, actor: User, job: ImportJob) -> None:
    """Apply the accepted records. If any now fails, nothing is applied."""
    if job.status == ImportStatus.COMMITTED:
        raise ConflictError("already_committed", "This import was already committed.")
    kind = get_kind(job.kind)
    for record in job.records:
        kind.apply(session, kind.record_model.model_validate(record))
    job.status = ImportStatus.COMMITTED
    job.committed_at = utc_now()
    audit.record(session, actor, "commit", job, after={"records": len(job.records)})
