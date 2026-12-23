-- a02 — Monthly trend with month-over-month and year-over-year growth.
-- Uses a complete month grid from dim_date so months with no sales would show as 0
-- (and LAG(…, 12) always compares the same calendar month).
-- Sales start 2016-05-18, so May 2016 is partial: growth against it is set to NULL.
WITH months AS (
    SELECT DISTINCT year_month, year_month_number, year, month_number
    FROM dim_date
    WHERE date BETWEEN DATE '2016-05-01' AND DATE '2025-12-31'
),
m AS (
    SELECT d.year_month, SUM(f.net_sales_usd) AS net_sales, SUM(f.gross_profit_usd) AS gross_profit,
           COUNT(DISTINCT f.order_key) AS orders
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year_month
)
SELECT g.year_month, g.year, g.month_number,
       ROUND(COALESCE(m.net_sales, 0), 2)     AS net_sales,
       ROUND(COALESCE(m.gross_profit, 0), 2)  AS gross_profit,
       COALESCE(m.orders, 0)                  AS orders,
       CASE WHEN g.year_month = '2016-06' THEN NULL ELSE
       ROUND(COALESCE(m.net_sales,0) / NULLIF(LAG(COALESCE(m.net_sales,0), 1)  OVER w, 0) - 1, 6) END AS net_sales_mom,
       CASE WHEN g.year_month = '2017-05' THEN NULL ELSE
       ROUND(COALESCE(m.net_sales,0) / NULLIF(LAG(COALESCE(m.net_sales,0), 12) OVER w, 0) - 1, 6) END AS net_sales_yoy
FROM months g LEFT JOIN m USING (year_month)
WINDOW w AS (ORDER BY g.year_month_number)
ORDER BY g.year_month_number;
