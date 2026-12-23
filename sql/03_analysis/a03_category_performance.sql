-- a03 — Category performance, latest two full years (2024, 2025).
-- Business question: which categories drive profit (not just revenue), and how is each trending?
WITH c AS (
    SELECT p.category, d.year,
           SUM(f.net_sales_usd) AS net_sales, SUM(f.gross_profit_usd) AS gross_profit,
           SUM(f.quantity) AS units, SUM(f.discount_usd) AS discounts, SUM(f.gross_sales_usd) AS gross_sales
    FROM fact_sales f
    JOIN dim_product p USING (product_key)
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.year IN (2024, 2025)
    GROUP BY p.category, d.year
)
SELECT cur.category,
       ROUND(cur.net_sales, 2)                                                   AS net_sales_2025,
       ROUND(cur.gross_profit, 2)                                                AS gross_profit_2025,
       ROUND(cur.gross_profit / cur.net_sales, 6)                                AS gross_margin_2025,
       ROUND(cur.net_sales / SUM(cur.net_sales) OVER (), 6)                      AS share_of_sales_2025,
       ROUND(cur.gross_profit / SUM(cur.gross_profit) OVER (), 6)                AS share_of_profit_2025,
       ROUND(cur.discounts / cur.gross_sales, 6)                                 AS discount_rate_2025,
       ROUND(prev.net_sales, 2)                                                  AS net_sales_2024,
       ROUND(cur.net_sales / prev.net_sales - 1, 6)                              AS net_sales_yoy,
       ROUND(cur.gross_profit / prev.gross_profit - 1, 6)                        AS gross_profit_yoy,
       ROUND(cur.gross_profit / cur.net_sales - prev.gross_profit / prev.net_sales, 6) AS margin_change_pts
FROM c cur JOIN c prev ON prev.category = cur.category AND prev.year = 2024
WHERE cur.year = 2025
ORDER BY gross_profit_2025 DESC;
