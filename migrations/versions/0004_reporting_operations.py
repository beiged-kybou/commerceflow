"""Add reporting views for payments, deliveries, stock, activations and conversations.

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

# One row per payment or refund. Refunds are negative, so a sum is what was kept.
FACT_PAYMENTS = """
CREATE VIEW reporting.fact_payments AS
SELECT p.id AS payment_id,
       p.order_id,
       (p.paid_at AT TIME ZONE 'Asia/Dhaka')::date AS paid_date,
       p.method,
       CASE p.kind WHEN 'refund' THEN -p.amount ELSE p.amount END AS amount,
       o.currency
FROM payments p
JOIN orders o ON o.id = p.order_id
"""

# One row per parcel. A parcel is on time when it arrives by the promised day.
FACT_DELIVERIES = """
CREATE VIEW reporting.fact_deliveries AS
SELECT d.order_id,
       COALESCE(d.courier, 'Unknown') AS courier,
       (d.shipped_at AT TIME ZONE 'Asia/Dhaka')::date AS shipped_date,
       (d.delivered_at AT TIME ZONE 'Asia/Dhaka')::date AS delivered_date,
       d.promised_on AS promised_date,
       (d.delivered_at AT TIME ZONE 'Asia/Dhaka')::date <= d.promised_on AS is_on_time
FROM deliveries d
"""

FACT_STOCK = """
CREATE VIEW reporting.fact_stock AS
SELECT product_id AS product_key, on_hand, reserved, on_hand - reserved AS available,
       on_hand - reserved <= reorder_level AS is_low
FROM stock_levels
"""

# One row per activation with the leads credited to it.
FACT_ACTIVATIONS = """
CREATE VIEW reporting.fact_activations AS
SELECT a.id AS activation_id, a.name, a.channel, a.stage, a.starts_on, a.ends_on,
       a.budget, a.spent, a.currency,
       COUNT(l.id) AS leads,
       COUNT(l.id) FILTER (WHERE l.stage = 'won') AS won_leads,
       COALESCE(SUM(l.estimated_value) FILTER (WHERE l.stage = 'won'), 0) AS won_value
FROM activations a
LEFT JOIN leads l ON l.activation_id = a.id
GROUP BY a.id
"""

# One row per conversation. Names and message texts are left out on purpose.
FACT_CONVERSATIONS = """
CREATE VIEW reporting.fact_conversations AS
SELECT id AS conversation_id, channel, status, customer_id AS customer_key,
       lead_id IS NOT NULL AS became_lead,
       (created_at AT TIME ZONE 'Asia/Dhaka')::date AS started_date
FROM conversations
"""

VIEWS = {
    "fact_payments": FACT_PAYMENTS,
    "fact_deliveries": FACT_DELIVERIES,
    "fact_stock": FACT_STOCK,
    "fact_activations": FACT_ACTIVATIONS,
    "fact_conversations": FACT_CONVERSATIONS,
}


def upgrade() -> None:
    """Create the views."""
    for definition in VIEWS.values():
        op.execute(definition)


def downgrade() -> None:
    """Drop the views."""
    for name in VIEWS:
        op.execute(f"DROP VIEW reporting.{name}")
