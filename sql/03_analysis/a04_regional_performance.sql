-- a04 — Performance by selling country (store country; the online store is its own row),
-- latest two full years. Online orders are attributed to 'Online', not to customer country.
WITH r AS (
    SELECT CASE WHEN s.channel = 'Online' THEN 'Online' ELSE s.country END AS region,
           s.channel, d.year,
           SUM(f.net_sales_usd) AS net_sales, SUM(f.gross_profit_usd) AS gross_profit,
           COUNT(DISTINCT f.order_key) AS orders
    FROM fact_sales f
    JOIN dim_store s USING (store_key)
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.year IN (2024, 2025)
    GROUP BY 1, 2, 3
)
SELECT cur.region, cur.channel,
       ROUND(cur.net_sales, 2)                                     AS net_sales_2025,
       ROUND(cur.gross_profit, 2)                                  AS gross_profit_2025,
       ROUND(cur.gross_profit / cur.net_sales, 6)                  AS gross_margin_2025,
       ROUND(cur.net_sales / SUM(cur.net_sales) OVER (), 6)        AS share_of_sales_2025,
       cur.orders                                                  AS orders_2025,
       ROUND(cur.net_sales / cur.orders, 2)                        AS avg_order_value_2025,
       ROUND(cur.net_sales / prev.net_sales - 1, 6)                AS net_sales_yoy,
       ROUND(cur.orders * 1.0 / prev.orders - 1, 6)                AS orders_yoy
FROM r cur LEFT JOIN r prev ON prev.region = cur.region AND prev.year = 2024
WHERE cur.year = 2025
ORDER BY net_sales_2025 DESC;
