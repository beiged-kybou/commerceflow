"""Create the reporting views that the app, Excel and Power BI all read.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# One row per order. Only qualifying orders count towards sales figures.
FACT_ORDERS = """
CREATE VIEW reporting.fact_orders AS
SELECT o.id AS order_id,
       o.customer_id AS customer_key,
       o.source AS channel,
       (o.ordered_at AT TIME ZONE 'Asia/Dhaka')::date AS order_date,
       o.status,
       o.status IN ('confirmed', 'processing', 'shipped', 'delivered') AS is_qualifying,
       o.currency,
       o.subtotal AS net_sales,
       o.shipping,
       o.tax,
       o.grand_total
FROM orders o
"""

# One row per order line.
FACT_ORDER_ITEMS = """
CREATE VIEW reporting.fact_order_items AS
SELECT i.id AS order_item_id,
       f.order_id,
       i.product_id AS product_key,
       f.order_date,
       f.is_qualifying,
       f.currency,
       i.quantity,
       i.quantity * i.unit_price AS gross_value,
       i.discount,
       i.line_total AS net_value
FROM order_items i
JOIN reporting.fact_orders f ON f.order_id = i.order_id
"""

# One row per customer. Names, emails and phone numbers are left out on purpose.
DIM_CUSTOMER = """
CREATE VIEW reporting.dim_customer AS
SELECT id AS customer_key,
       COALESCE(district, 'Unknown') AS district,
       created_at::date AS created_date
FROM customers
"""

DIM_PRODUCT = """
CREATE VIEW reporting.dim_product AS
SELECT id AS product_key, sku, name, category, unit_price, currency, is_active
FROM products
"""

# One row per day between the first and the last order.
DIM_DATE = """
CREATE VIEW reporting.dim_date AS
SELECT day::date AS date,
       EXTRACT(year FROM day)::int AS year,
       EXTRACT(quarter FROM day)::int AS quarter,
       EXTRACT(month FROM day)::int AS month,
       EXTRACT(isodow FROM day)::int AS iso_weekday
FROM (SELECT MIN(order_date) AS first_day, MAX(order_date) AS last_day
      FROM reporting.fact_orders) AS bounds,
     generate_series(first_day, last_day, interval '1 day') AS day
"""


def upgrade() -> None:
    """Create the schema and its views; facts come before the views that use them."""
    op.execute("CREATE SCHEMA reporting")
    for view in (FACT_ORDERS, FACT_ORDER_ITEMS, DIM_CUSTOMER, DIM_PRODUCT, DIM_DATE):
        op.execute(view)


def downgrade() -> None:
    """Drop the schema with everything in it."""
    op.execute("DROP SCHEMA reporting CASCADE")
