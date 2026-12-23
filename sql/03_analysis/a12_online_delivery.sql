-- a12 — Order-to-delivery time for online orders by year (physical-store orders are
-- handed over same day in this dataset). Supports the "online channel" discussion.
WITH o AS (
    SELECT order_key, MIN(order_date) AS order_date, MAX(delivery_days) AS delivery_days
    FROM fact_sales WHERE store_key = 999999 GROUP BY order_key
)
SELECT year(order_date) AS year, COUNT(*) AS online_orders,
       ROUND(AVG(delivery_days), 4) AS avg_delivery_days,
       quantile_disc(delivery_days, 0.5) AS median_delivery_days,
       quantile_disc(delivery_days, 0.9) AS p90_delivery_days
FROM o GROUP BY 1 ORDER BY 1;
