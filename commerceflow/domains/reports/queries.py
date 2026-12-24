"""SQL behind each figure. KPI definitions are written beside the query they describe."""

# Orders: qualifying orders only (confirmed, processing, shipped, delivered).
# Net sales: line values after discounts, before shipping and tax.
# Repeat rate: share of the period's buyers with at least two qualifying orders in it.
TOTALS = """
WITH qualifying AS (
    SELECT customer_key, net_sales
    FROM reporting.fact_orders
    WHERE is_qualifying AND currency = :currency AND order_date BETWEEN :start AND :end
), buyers AS (
    SELECT COUNT(*) AS order_count FROM qualifying GROUP BY customer_key
)
SELECT COUNT(*) AS orders,
       COALESCE(SUM(net_sales), 0) AS net_sales,
       COALESCE(ROUND(AVG(net_sales), 2), 0) AS average_order_value,
       COALESCE((SELECT AVG((order_count >= 2)::int) FROM buyers), 0)::float
           AS repeat_customer_rate
FROM qualifying
"""

DAILY = """
SELECT day::date AS day,
       COUNT(f.order_id) AS orders,
       COALESCE(SUM(f.net_sales), 0) AS net_sales
FROM generate_series(CAST(:start AS date), CAST(:end AS date), interval '1 day') AS day
LEFT JOIN reporting.fact_orders f
       ON f.order_date = day::date AND f.is_qualifying AND f.currency = :currency
GROUP BY day
ORDER BY day
"""

CHANNELS = """
SELECT channel, COUNT(*) AS orders, SUM(net_sales) AS net_sales
FROM reporting.fact_orders
WHERE is_qualifying AND currency = :currency AND order_date BETWEEN :start AND :end
GROUP BY channel
ORDER BY net_sales DESC, channel
"""

# Lead conversion: won leads divided by leads that are won or lost.
OPEN_WORK = """
SELECT (SELECT COUNT(*) FROM tasks WHERE status = 'open' AND due_at < now()) AS overdue_tasks,
       (SELECT COUNT(*) FROM orders WHERE status IN ('confirmed', 'processing')) AS orders_to_ship,
       (SELECT COUNT(*) FROM source_events WHERE status = 'quarantined') AS quarantined_events,
       (SELECT COALESCE(AVG((stage = 'won')::int), 0) FROM leads WHERE stage IN ('won', 'lost'))
           ::float AS lead_conversion_rate
"""

# Order lines in the canonical import format. Customers appear only as internal ids.
# Orders entered by hand have no outside number, so their own id takes its place.
ORDER_LINES = """
SELECT o.source, COALESCE(o.external_order_id, o.id) AS external_order_id, o.ordered_at,
       o.customer_id AS customer_external_id,
       o.currency, o.status, i.sku, p.name AS product_name, i.quantity, i.unit_price,
       i.discount AS discount_amount
FROM orders o
JOIN order_items i ON i.order_id = o.id
JOIN products p ON p.id = i.product_id
ORDER BY o.ordered_at, o.id, i.line_number
"""
