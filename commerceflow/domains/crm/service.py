"""Creates leads and tasks, and records when tasks are finished."""

from sqlalchemy.orm import Session

from commerceflow.db.base import Base, utc_now
from commerceflow.db.queries import get_or_404
from commerceflow.domains.audit import service as audit
from commerceflow.domains.crm.schemas import LeadInput, TaskInput
from commerceflow.models import Activation, Customer, Lead, Order, Task, TaskStatus, User


def _require_if_given(session: Session, model: type[Base], record_id: str | None) -> None:
    """Check that an optional link points at a real record."""
    if record_id is not None:
        get_or_404(session, model, record_id)


def create_lead(session: Session, details: LeadInput) -> Lead:
    """Add a lead."""
    _require_if_given(session, Customer, details.customer_id)
    _require_if_given(session, Activation, details.activation_id)
    lead = Lead(**details.model_dump())
    session.add(lead)
    session.flush()
    return lead


def create_task(session: Session, details: TaskInput) -> Task:
    """Add a follow-up task."""
    _require_if_given(session, Lead, details.lead_id)
    _require_if_given(session, Order, details.order_id)
    _require_if_given(session, Activation, details.activation_id)
    task = Task(**details.model_dump())
    session.add(task)
    session.flush()
    return task


def set_task_status(session: Session, actor: User, task: Task, status: TaskStatus) -> None:
    """Finish or reopen a task, keeping its completion time in step."""
    if task.status == status:
        return
    completed_at = utc_now() if status is TaskStatus.DONE else None
    audit.update_record(session, actor, task, {"status": status, "completed_at": completed_at})
