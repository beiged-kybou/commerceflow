"""Generates the same believable demo business every time for a given random seed."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from random import Random

from sqlalchemy.orm import Session

from commerceflow.core.money import ZERO, to_money
from commerceflow.domains.crm.schemas import LeadInput, TaskInput
from commerceflow.domains.crm.service import create_lead, create_task
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.domains.orders.schemas import OrderInput, OrderItemInput
from commerceflow.domains.orders.service import record_order
from commerceflow.domains.products.service import create_product
from commerceflow.models import LeadStage, OrderStatus
from commerceflow.seed import catalogue

SHIPPING_FEES = [60, 80, 120]
DISCOUNT_CHANCE = 0.2
DISCOUNT_RATE = to_money("0.10")
MAX_LINES = 3


@dataclass(frozen=True)
class SeedSize:
    """How much data to generate."""

    customers: int = 140
    orders: int = 520
    days: int = 90
    leads: int = 18
    tasks: int = 14


def make_customers(random: Random, count: int) -> list[CustomerInput]:
    """Invent customers. No phone numbers, since any number might be real."""
    return [
        CustomerInput(
            name=f"{random.choice(catalogue.FIRST_NAMES)} {random.choice(catalogue.LAST_NAMES)}",
            email=f"customer{number}@example.com",
            district=random.choice(catalogue.DISTRICTS),
            external_id=f"C-{number}",
        )
        for number in range(1, count + 1)
    ]


def _pick_status(random: Random, age_in_days: int) -> OrderStatus:
    """Choose a status that suits the age of the order."""
    if random.random() < 0.06:
        return OrderStatus.CANCELLED
    if age_in_days > 7:
        return OrderStatus.RETURNED if random.random() < 0.04 else OrderStatus.DELIVERED
    if age_in_days > 3:
        return OrderStatus.SHIPPED
    return random.choice([OrderStatus.CONFIRMED, OrderStatus.PROCESSING])


def _make_items(random: Random) -> list[OrderItemInput]:
    """Fill a basket with one to three different products."""
    products = random.sample(catalogue.PRODUCTS, random.randint(1, MAX_LINES))
    items = []
    for product in products:
        quantity = random.choice([1, 1, 1, 2, 3])
        discounted = random.random() < DISCOUNT_CHANCE
        discount = to_money(product.unit_price * quantity * DISCOUNT_RATE) if discounted else ZERO
        items.append(
            OrderItemInput(
                sku=product.sku,
                quantity=quantity,
                unit_price=product.unit_price,
                discount=discount,
            )
        )
    return items


def make_order(
    random: Random, number: int, customers: list[CustomerInput], now: datetime, days: int
) -> OrderInput:
    """Invent one order. Squaring the random age makes recent days busier."""
    age = timedelta(days=days * random.random() ** 1.4)
    # A skewed pick lets a few customers buy often, as in a real shop.
    customer = customers[int(len(customers) * random.random() ** 1.6)]
    channels = list(catalogue.CHANNELS)
    channel = random.choices(channels, weights=list(catalogue.CHANNELS.values()))[0]
    return OrderInput(
        source=channel,
        external_order_id=f"DEMO-{number:05}",
        customer=customer,
        status=_pick_status(random, age.days),
        ordered_at=now - age,
        currency="BDT",
        items=_make_items(random),
        shipping=to_money(random.choice(SHIPPING_FEES)),
        notes="Synthetic demo order",
    )


def seed_leads(session: Session, random: Random, count: int) -> None:
    """Add leads spread over every stage."""
    for _ in range(count):
        details = LeadInput(
            title=random.choice(catalogue.LEAD_TITLES),
            source=random.choice(list(catalogue.CHANNELS)),
            estimated_value=to_money(random.randrange(5_000, 90_000, 500)),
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
    customers = make_customers(random, size.customers)
    for number in range(1, size.orders + 1):
        record_order(session, make_order(random, number, customers, now, size.days))
    seed_leads(session, random, size.leads)
    seed_tasks(session, random, size.tasks, now)
