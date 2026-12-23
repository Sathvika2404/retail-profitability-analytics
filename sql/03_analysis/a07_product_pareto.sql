-- a07 — Product contribution and Pareto (ABC) analysis on gross profit, latest full year (2025).
-- A = products making up the first 80% of gross profit, B = next 15%, C = last 5%.
WITH p AS (
    SELECT f.product_key, pr.product_name, pr.category, pr.subcategory, pr.brand,
           SUM(f.net_sales_usd) AS net_sales, SUM(f.gross_profit_usd) AS gross_profit, SUM(f.quantity) AS units
    FROM fact_sales f
    JOIN dim_product pr USING (product_key)
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.year = 2025
    GROUP BY ALL
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY gross_profit DESC, product_key)                         AS profit_rank,
           SUM(gross_profit) OVER (ORDER BY gross_profit DESC, product_key ROWS UNBOUNDED PRECEDING)
               / SUM(gross_profit) OVER ()                                                    AS cum_profit_share,
           COUNT(*) OVER ()                                                                   AS products_sold
    FROM p
)
SELECT product_key, product_name, category, subcategory, brand,
       ROUND(net_sales, 2) AS net_sales_2025, ROUND(gross_profit, 2) AS gross_profit_2025,
       ROUND(gross_profit / net_sales, 6) AS gross_margin_2025, units AS units_2025,
       profit_rank, products_sold,
       ROUND(profit_rank * 1.0 / products_sold, 6) AS cum_product_share,
       ROUND(cum_profit_share, 6) AS cum_profit_share,
       CASE WHEN cum_profit_share - gross_profit / SUM(gross_profit) OVER () < 0.80 THEN 'A'
            WHEN cum_profit_share - gross_profit / SUM(gross_profit) OVER () < 0.95 THEN 'B'
            ELSE 'C' END AS abc_class
FROM ranked
ORDER BY profit_rank;
