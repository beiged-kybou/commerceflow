"""Invents the orders of the demo business, with their parcels and payments."""

from datetime import datetime, timedelta
from random import Random

from commerceflow.core.money import ZERO, sum_money, to_money
from commerceflow.domains.customers.schemas import CustomerInput
from commerceflow.domains.deliveries.schemas import ChannelDelivery
from commerceflow.domains.orders.schemas import OrderInput, OrderItemInput
from commerceflow.domains.payments.schemas import ChannelPayment
from commerceflow.models import OrderStatus, PaymentKind, PaymentMethod
from commerceflow.seed import catalogue

SHIPPING_FEES = [60, 80, 120]
DISCOUNT_CHANCE = 0.2
DISCOUNT_RATE = to_money("0.10")
MAX_LINES = 3
PROMISED_DAYS = 6
HAS_LEFT = {OrderStatus.SHIPPED, OrderStatus.DELIVERED, OrderStatus.RETURNED}
HAS_ARRIVED = {OrderStatus.DELIVERED, OrderStatus.RETURNED}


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


def make_delivery(random: Random, order: OrderInput, now: datetime) -> ChannelDelivery:
    """Promise a day and, once the order has left, say when it left and arrived."""
    shipped_at = order.ordered_at + timedelta(hours=random.randint(8, 60))
    travel = timedelta(days=random.choice([1, 2, 2, 3, 3, 4, 6]))
    return ChannelDelivery(
        courier=random.choice(catalogue.COURIERS),
        promised_on=(order.ordered_at + timedelta(days=PROMISED_DAYS)).date(),
        shipped_at=shipped_at if order.status in HAS_LEFT else None,
        delivered_at=min(shipped_at + travel, now) if order.status in HAS_ARRIVED else None,
    )


def make_payments(
    random: Random, order: OrderInput, delivered_at: datetime | None
) -> list[ChannelPayment]:
    """Pay cash on arrival, or anything else in advance. A returned order is paid back."""
    methods = list(catalogue.PAYMENT_METHODS)
    weights = list(catalogue.PAYMENT_METHODS.values())
    method = PaymentMethod(random.choices(methods, weights=weights)[0])
    paid_at = delivered_at if method is PaymentMethod.CASH else order.ordered_at
    if order.status is OrderStatus.CANCELLED or paid_at is None:
        return []
    total = sum_money([*(item.total for item in order.items), order.shipping])
    paid = ChannelPayment(external_id="paid", method=method, amount=total, paid_at=paid_at)
    if order.status is not OrderStatus.RETURNED:
        return [paid]
    return [paid, paid.model_copy(update={"external_id": "refund", "kind": PaymentKind.REFUND})]


def complete_order(random: Random, order: OrderInput, now: datetime) -> OrderInput:
    """Add the parcel and the payments that suit the status of an order."""
    delivery = make_delivery(random, order, now)
    payments = make_payments(random, order, delivery.delivered_at)
    return order.model_copy(update={"delivery": delivery, "payments": payments})
