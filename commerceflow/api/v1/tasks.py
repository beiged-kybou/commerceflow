"""Follow-up tasks."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import select

from commerceflow.api.dependencies import PagingDep, SessionDep, StaffUser
from commerceflow.api.envelope import Envelope, wrap, wrap_page
from commerceflow.db.queries import get_or_404, paginate
from commerceflow.domains.crm import service
from commerceflow.domains.crm.schemas import TaskInput, TaskStatusChange, TaskView
from commerceflow.models import Task, TaskStatus

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=Envelope[list[TaskView]])
def list_tasks(
    session: SessionDep, _: StaffUser, paging: PagingDep, status: TaskStatus | None = None
) -> dict[str, Any]:
    """List tasks, the most urgent first."""
    statement = select(Task).order_by(Task.status.desc(), Task.due_at, Task.id)
    if status:
        statement = statement.where(Task.status == status)
    return wrap_page(paginate(session, statement, paging.limit, paging.offset))


@router.post("", status_code=201, response_model=Envelope[TaskView])
def create_task(details: TaskInput, session: SessionDep, _: StaffUser) -> dict[str, Any]:
    """Add a task."""
    return wrap(service.create_task(session, details))


@router.post("/{task_id}/status", response_model=Envelope[TaskView])
def change_task_status(
    task_id: str, change: TaskStatusChange, session: SessionDep, user: StaffUser
) -> dict[str, Any]:
    """Finish or reopen a task."""
    task = get_or_404(session, Task, task_id)
    service.set_task_status(session, user, task, change.status)
    return wrap(task)
