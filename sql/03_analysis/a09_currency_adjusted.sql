-- a09 — Currency-adjusted (constant-currency) growth.
-- Reported growth is in USD. Customers paid in five currencies, so part of USD growth
-- can come purely from exchange-rate movement. Constant-currency (CC) revenue restates
-- the current year's local-currency revenue at the PRIOR year's average rate:
--   CC revenue(y) = Σ_currency  local_revenue(y, c) / avg_rate(y−1, c)
--   FX impact     = reported USD growth − constant-currency growth
-- avg_rate is revenue-weighted: local revenue / USD revenue for that currency and year.
WITH cy AS (
    SELECT d.year, f.currency_code,
           SUM(f.net_sales_usd)   AS usd,
           SUM(f.net_sales_local) AS lcl
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.is_full_sales_year
    GROUP BY d.year, f.currency_code
),
r AS (
    SELECT cur.year, cur.currency_code, cur.usd, cur.lcl,
           cur.lcl / cur.usd                         AS avg_rate,
           prev.usd                                  AS usd_prev,
           prev.lcl                                  AS lcl_prev,
           cur.lcl / (prev.lcl / prev.usd)           AS cc_usd     -- current local at prior-year rate
    FROM cy cur LEFT JOIN cy prev ON prev.currency_code = cur.currency_code AND prev.year = cur.year - 1
)
SELECT year, currency_code,
       ROUND(usd, 2)                                 AS net_sales_usd,
       ROUND(lcl, 2)                                 AS net_sales_local,
       ROUND(avg_rate, 6)                            AS avg_usd_to_local_rate,
       ROUND(usd / usd_prev - 1, 6)                  AS reported_growth_usd,
       ROUND(lcl / lcl_prev - 1, 6)                  AS constant_currency_growth,      -- for one currency, CC growth = local-currency growth
       ROUND(cc_usd, 2)                              AS constant_currency_sales_usd,
       ROUND((usd / usd_prev - 1) - (lcl / lcl_prev - 1), 6) AS fx_impact_pts
FROM r
UNION ALL
SELECT year, 'ALL' AS currency_code,
       ROUND(SUM(usd), 2), NULL, NULL,
       ROUND(SUM(usd) / SUM(usd_prev) - 1, 6),
       ROUND(SUM(cc_usd) / SUM(usd_prev) - 1, 6),                       -- constant_currency_growth (all currencies)
       ROUND(SUM(cc_usd), 2),
       ROUND(SUM(usd) / SUM(usd_prev) - SUM(cc_usd) / SUM(usd_prev), 6)
FROM r WHERE usd_prev IS NOT NULL GROUP BY year
ORDER BY year, currency_code;
