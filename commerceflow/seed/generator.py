"""Generates the same believable demo business every time for a given random seed."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from random import Random

from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceflow.core.money import to_money
from commerceflow.domains.activations.schemas import ActivationInput
from commerceflow.domains.activations.service import create_activation
from commerceflow.domains.conversations.schemas import MessageInput
from commerceflow.domains.conversations.service import record_message
from commerceflow.domains.crm.schemas import LeadInput, TaskInput
from commerceflow.domains.crm.service import create_lead, create_task
from commerceflow.domains.orders.channel import record_order
from commerceflow.domains.products.service import create_product
from commerceflow.domains.stock.schemas import StockCount
from commerceflow.domains.stock.service import record_count
from commerceflow.models import ConversationStatus, Direction, LeadStage, Product
from commerceflow.seed import catalogue
from commerceflow.seed.orders import complete_order, make_customers, make_order

SHELF_SIZES = [12, 18, 25, 38, 52, 70]
REORDER_LEVEL = 10


@dataclass(frozen=True)
class SeedSize:
    """How much data to generate."""

    customers: int = 140
    orders: int = 520
    days: int = 90
    leads: int = 42
    tasks: int = 14


def seed_orders(session: Session, random: Random, size: SeedSize, now: datetime) -> None:
    """Record the orders through the same code that real channels use."""
    customers = make_customers(random, size.customers)
    for number in range(1, size.orders + 1):
        order = make_order(random, number, customers, now, size.days)
        record_order(session, complete_order(random, order, now))


def seed_stock(session: Session, random: Random) -> None:
    """Count every shelf. A few products are nearly sold out."""
    for product in session.scalars(select(Product).order_by(Product.sku)):
        count = StockCount(on_hand=random.choice(SHELF_SIZES), reorder_level=REORDER_LEVEL)
        record_count(session, product, count)


def seed_conversations(session: Session, random: Random, now: datetime) -> None:
    """Fill the inbox. The other side always writes first; an answer closes the chat."""
    for number, (channel, name, texts) in enumerate(catalogue.CONVERSATIONS, start=1):
        started_at = now - timedelta(hours=random.randint(2, 70))
        for turn, text in enumerate(texts):
            details = MessageInput(
                channel=channel,
                contact_id=f"demo-contact-{number}",
                contact_name=name,
                direction=Direction.OUTBOUND if turn % 2 else Direction.INBOUND,
                text=text,
                sent_at=started_at + timedelta(minutes=9 * turn),
            )
            conversation = record_message(session, details)
        if details.direction is Direction.OUTBOUND:
            conversation.status = ConversationStatus.HANDLED


def seed_activations(session: Session, random: Random, now: datetime) -> list[str]:
    """Add the campaigns and return their ids."""
    ids = []
    for name, channel, first, last, stage, share_spent in catalogue.ACTIVATIONS:
        details = ActivationInput(
            name=name,
            channel=channel,
            starts_on=(now + timedelta(days=first)).date(),
            ends_on=(now + timedelta(days=last)).date(),
            budget=to_money(random.randrange(8_000, 40_000, 1_000)),
        )
        activation = create_activation(session, details)
        activation.stage = stage
        activation.spent = to_money(details.budget * Decimal(share_spent))
        ids.append(activation.id)
    return ids


def seed_leads(session: Session, random: Random, count: int, activation_ids: list[str]) -> None:
    """Add leads spread over every stage, most of them credited to an activation."""
    for _ in range(count):
        details = LeadInput(
            title=random.choice(catalogue.LEAD_TITLES),
            source=random.choice(list(catalogue.CHANNELS)),
            estimated_value=to_money(random.randrange(5_000, 90_000, 500)),
            activation_id=random.choice([*activation_ids, None]),
        )
        create_lead(session, details).stage = random.choice(list(LeadStage))


def seed_tasks(session: Session, random: Random, count: int, now: datetime) -> None:
    """Add tasks due from three days ago to a week from now."""
    for _ in range(count):
        due_at = now + timedelta(hours=random.randint(-72, 168))
        create_task(session, TaskInput(title=random.choice(catalogue.TASK_TITLES), due_at=due_at))


def seed_business(session: Session, random: Random, size: SeedSize, now: datetime) -> None:
    """Create the whole demo business."""
    for product in catalogue.PRODUCTS:
        create_product(session, product)
    seed_orders(session, random, size, now)
    seed_stock(session, random)
    seed_conversations(session, random, now)
    *started, _ = seed_activations(session, random, now)  # the last one is still planned
    seed_leads(session, random, size.leads, started)
    seed_tasks(session, random, size.tasks, now)
