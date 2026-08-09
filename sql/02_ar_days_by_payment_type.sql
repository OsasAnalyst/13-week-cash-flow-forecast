SELECT * FROM orders;
SELECT * FROM order_payments;

-- ar_days_by_payment_type
-- Calculate AR days (order_approved_at - order_purchase_timestamp) by payment_type


SELECT 
	p.payment_type,
    COUNT(*) AS order_count,
    AVG(DATEDIFF(o.order_approved_at, o.order_purchase_timestamp)) as avg_ar_days,
    MIN(DATEDIFF(o.order_approved_at, o.order_purchase_timestamp)) as min_ar_days,
    MAX(DATEDIFF(o.order_approved_at, o.order_purchase_timestamp)) as max_ar_days
FROM orders o
JOIN order_payments p ON o.order_id = p.order_id
WHERE o.order_approved_at IS NOT NULL
GROUP BY p.payment_type
ORDER BY avg_ar_days DESC;



-- Find outliers
SELECT
    o.order_id,
    p.payment_type,
    o.order_purchase_timestamp,
    o.order_approved_at,
    DATEDIFF(o.order_approved_at, o.order_purchase_timestamp) AS ar_days
FROM orders o
JOIN order_payments p ON o.order_id = p.order_id
WHERE p.payment_type = 'credit_card'
  AND o.order_approved_at IS NOT NULL
ORDER BY ar_days DESC
LIMIT 10;

-- Average, min, max, median AR days by payment type
-- Excludes one outlier order with a 188-day approval gap

CREATE TABLE ar_days_by_payment_type AS
WITH base AS (
    SELECT
        p.payment_type,
        DATEDIFF(o.order_approved_at, o.order_purchase_timestamp) AS ar_days
    FROM orders o
    JOIN order_payments p ON o.order_id = p.order_id
    WHERE o.order_approved_at IS NOT NULL
      AND DATEDIFF(o.order_approved_at, o.order_purchase_timestamp) < 100
),
ranked AS (
    SELECT
        payment_type,
        ar_days,
        ROW_NUMBER() OVER (PARTITION BY payment_type ORDER BY ar_days) AS rn,
        COUNT(*) OVER (PARTITION BY payment_type) AS cnt
    FROM base
),
medians AS (
    SELECT
        payment_type,
        AVG(ar_days) AS median_ar_days
    FROM ranked
    WHERE rn IN (FLOOR((cnt + 1) / 2), CEIL((cnt + 1) / 2))
    GROUP BY payment_type
),
stats AS (
    SELECT
        payment_type,
        COUNT(*) AS order_count,
        ROUND(AVG(ar_days), 2) AS avg_ar_days,
        MIN(ar_days) AS min_ar_days,
        MAX(ar_days) AS max_ar_days
    FROM base
    GROUP BY payment_type
)
SELECT
    s.payment_type,
    s.order_count,
    s.avg_ar_days,
    m.median_ar_days,
    s.min_ar_days,
    s.max_ar_days
FROM stats s
JOIN medians m ON s.payment_type = m.payment_type
ORDER BY m.median_ar_days DESC;
