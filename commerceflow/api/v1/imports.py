"""File imports: upload for a preview, then commit."""

from typing import Annotated, Any

from fastapi import APIRouter, File, Form, Response, UploadFile
from sqlalchemy import select

from commerceflow.api.dependencies import ManagerUser, PagingDep, SessionDep
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.core.config import get_settings
from commerceflow.core.errors import DomainError
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.imports import service
from commerceflow.domains.imports.schemas import ImportView, RowError
from commerceflow.domains.reports.files import to_csv
from commerceflow.models import ImportJob

router = APIRouter(prefix="/imports", tags=["imports"])


def _read_upload(upload: UploadFile) -> bytes:
    """Read an upload, refusing files over the size limit."""
    limit = get_settings().max_upload_bytes
    content = upload.file.read(limit + 1)
    if len(content) > limit:
        raise DomainError("file_too_large", f"The file is larger than {limit // 1000} kB.")
    return content


@router.get("", response_model=Envelope[list[ImportView]])
def list_imports(session: SessionDep, _: ManagerUser, paging: PagingDep) -> dict[str, Any]:
    """List imports, newest first."""
    statement = select(ImportJob).order_by(ImportJob.created_at.desc(), ImportJob.id)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[ImportView])
def preview_import(
    session: SessionDep,
    _: ManagerUser,
    kind: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
) -> dict[str, Any]:
    """Check a file and report what committing it would change."""
    return wrap(service.preview_import(session, kind, file.filename or "", _read_upload(file)))


@router.post("/{import_id}/commit", response_model=Envelope[ImportView])
def commit_import(import_id: str, session: SessionDep, user: ManagerUser) -> dict[str, Any]:
    """Apply a previewed import."""
    job = get_or_404(session, ImportJob, import_id)
    service.commit_import(session, user, job)
    return wrap(job)


@router.get("/{import_id}/errors.csv")
def download_errors(import_id: str, session: SessionDep, _: ManagerUser) -> Response:
    """Download the rejected rows with the reason for each."""
    job = get_or_404(session, ImportJob, import_id)
    return Response(to_csv(job.errors, list(RowError.model_fields)), media_type="text/csv")
