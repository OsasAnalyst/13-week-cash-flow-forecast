SELECT * FROM orders;
SELECT * FROM order_payments;


-- weekly_order_volume
CREATE TABLE weekly_order_volume AS 
SELECT
	YEARWEEK(o.order_purchase_timestamp, 1) AS order_week,
    MIN(DATE(o.order_purchase_timestamp)) AS week_start_approx,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(SUM(p.payment_value), 2) AS total_revenue
FROM orders o
JOIN order_payments p ON o.order_id = p.order_id
WHERE order_status != "canceled"
GROUP BY order_week
ORDER BY order_week
