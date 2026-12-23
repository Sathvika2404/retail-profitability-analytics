-- a08 — Store productivity, latest full year (2025), physical stores open at any point in 2025.
-- Annualised to the days each store was open in 2025, so a store that opened mid-year is
-- not penalised. The online store has no floor area and is excluded from per-m² metrics.
WITH s AS (
    SELECT st.store_key, st.store_name, st.country, st.square_meters, st.store_status,
           GREATEST(st.open_date, DATE '2025-01-01')                         AS period_start,
           LEAST(COALESCE(st.close_date, DATE '2025-12-31'), DATE '2025-12-31') AS period_end
    FROM dim_store st
    WHERE st.channel = 'Physical store'
      AND st.open_date <= DATE '2025-12-31'
      AND (st.close_date IS NULL OR st.close_date >= DATE '2025-01-01')
),
f AS (
    SELECT store_key, SUM(net_sales_usd) AS net_sales, SUM(gross_profit_usd) AS gross_profit,
           COUNT(DISTINCT order_key) AS orders
    FROM fact_sales WHERE order_date BETWEEN DATE '2025-01-01' AND DATE '2025-12-31'
    GROUP BY store_key
),
k AS (
    SELECT s.*, date_diff('day', s.period_start, s.period_end) + 1 AS open_days,
           COALESCE(f.net_sales, 0) AS net_sales, COALESCE(f.gross_profit, 0) AS gross_profit,
           COALESCE(f.orders, 0) AS orders
    FROM s LEFT JOIN f USING (store_key)
)
SELECT store_key, store_name, country, square_meters, store_status, open_days,
       ROUND(net_sales, 2)                                                    AS net_sales_2025,
       ROUND(gross_profit, 2)                                                 AS gross_profit_2025,
       orders                                                                 AS orders_2025,
       ROUND(net_sales * 365.0 / open_days / square_meters, 2)                AS annualised_sales_per_m2,
       ROUND(gross_profit * 365.0 / open_days / square_meters, 2)             AS annualised_profit_per_m2,
       ROUND(net_sales / open_days, 2)                                        AS sales_per_open_day,
       ROUND(PERCENT_RANK() OVER (ORDER BY net_sales * 1.0 / open_days / square_meters), 4) AS productivity_percentile,
       NTILE(4) OVER (ORDER BY net_sales * 1.0 / open_days / square_meters)   AS productivity_quartile
FROM k
ORDER BY annualised_sales_per_m2 DESC;
