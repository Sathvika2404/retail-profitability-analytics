-- a01 — Headline KPIs by calendar year, with year-over-year change.
-- Business question: how have revenue, profit, margin and order economics trended?
-- Note: 2016 is a partial year (sales start 2016-05-18); its YoY is not meaningful.
WITH orders_y AS (
    SELECT d.year,
           f.order_key,
           SUM(f.net_sales_usd)     AS order_net_sales,
           SUM(f.quantity)          AS order_units
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year, f.order_key
),
yearly AS (
    SELECT d.year,
           SUM(f.gross_sales_usd)                       AS gross_sales,
           SUM(f.discount_usd)                          AS discounts,
           SUM(f.net_sales_usd)                         AS net_sales,
           SUM(f.cogs_usd)                              AS cogs,
           SUM(f.gross_profit_usd)                      AS gross_profit,
           SUM(f.quantity)                              AS units,
           COUNT(*)                                     AS order_lines
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year
),
order_stats AS (
    SELECT year, COUNT(*) AS orders, AVG(order_net_sales) AS avg_order_value, AVG(order_units) AS units_per_order
    FROM orders_y GROUP BY year
)
SELECT y.year,
       (y.year BETWEEN 2017 AND 2025)                                     AS is_full_year,
       ROUND(y.net_sales, 2)                                              AS net_sales,
       ROUND(y.gross_sales, 2)                                            AS gross_sales,
       ROUND(y.discounts, 2)                                              AS discounts,
       ROUND(y.cogs, 2)                                                   AS cogs,
       ROUND(y.gross_profit, 2)                                           AS gross_profit,
       ROUND(y.gross_profit / y.net_sales, 6)                             AS gross_margin_pct,
       ROUND(y.discounts / y.gross_sales, 6)                              AS discount_rate,
       o.orders,
       y.units,
       ROUND(o.avg_order_value, 2)                                        AS avg_order_value,
       ROUND(o.units_per_order, 4)                                        AS units_per_order,
       ROUND(y.net_sales / LAG(y.net_sales) OVER (ORDER BY y.year) - 1, 6)       AS net_sales_yoy,
       ROUND(y.gross_profit / LAG(y.gross_profit) OVER (ORDER BY y.year) - 1, 6) AS gross_profit_yoy,
       ROUND(o.orders * 1.0 / LAG(o.orders) OVER (ORDER BY y.year) - 1, 6)       AS orders_yoy
FROM yearly y JOIN order_stats o USING (year)
ORDER BY y.year;
