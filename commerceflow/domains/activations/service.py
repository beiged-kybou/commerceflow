"""Creates activations and adds up the leads credited to them."""

from typing import Any, cast

from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session

from commerceflow.core.money import ZERO
from commerceflow.db.queries import Page
from commerceflow.domains.activations.schemas import ActivationInput, ActivationView
from commerceflow.models import Activation, Lead, LeadStage, Task, TaskStatus


def create_activation(session: Session, details: ActivationInput) -> Activation:
    """Add an activation that has cost nothing yet."""
    activation = Activation(**details.model_dump(), spent=ZERO)
    session.add(activation)
    session.flush()
    return activation


def _with_results() -> Select[Any]:
    """Select activations together with their leads and open tasks."""
    is_won = Lead.stage == LeadStage.WON
    leads = (
        select(
            Lead.activation_id,
            func.count().label("leads"),
            func.count().filter(is_won).label("won_leads"),
            func.sum(case((is_won, Lead.estimated_value), else_=0)).label("won_value"),
        )
        .group_by(Lead.activation_id)
        .subquery()
    )
    tasks = (
        select(Task.activation_id, func.count().label("open_tasks"))
        .where(Task.status == TaskStatus.OPEN)
        .group_by(Task.activation_id)
        .subquery()
    )
    results = [
        func.coalesce(column, 0).label(column.name)
        for column in (leads.c.leads, leads.c.won_leads, leads.c.won_value, tasks.c.open_tasks)
    ]
    statement = (
        select(Activation, *results)
        .outerjoin(leads, leads.c.activation_id == Activation.id)
        .outerjoin(tasks, tasks.c.activation_id == Activation.id)
        .order_by(Activation.starts_on.desc(), Activation.id)
    )
    return cast(Select[Any], statement)


def _to_view(row: Any) -> ActivationView:
    """Join an activation with its results."""
    activation, *results = row
    names = ("leads", "won_leads", "won_value", "open_tasks")
    return ActivationView.model_validate(
        {**vars(activation), **dict(zip(names, results, strict=True))}
    )


def list_activations(session: Session, limit: int, offset: int) -> Page[ActivationView]:
    """Return one page of activations, the latest first."""
    total = session.scalar(select(func.count()).select_from(Activation)) or 0
    rows = session.execute(_with_results().limit(limit).offset(offset))
    return Page(items=[_to_view(row) for row in rows], total=total)


def view_activation(session: Session, activation: Activation) -> ActivationView:
    """Return one activation with its results."""
    session.flush()
    session.refresh(activation)
    row = session.execute(_with_results().where(Activation.id == activation.id)).one()
    return _to_view(row)
