-- a06 — Price-Volume-Mix (PVM) bridge of net sales, every consecutive full-year pair.
-- Decomposes ΔNet sales into:
--   price   = Σ q1·(p1 − p0)                         continuing products
--   mix     = Σ q1·p0 − Q1c·P̄0                        shift toward higher/lower-priced products
--   volume  = (Q1c − Q0c)·P̄0                          more/fewer units at last year's average price
--   new     = revenue of products not sold in the prior year
--   lost    = −revenue of products sold last year but not this year
-- where p = net sales / units per product, Q·c = total units of continuing products,
-- P̄0 = prior-year average price of continuing products. The five effects sum exactly to ΔNet sales
-- (asserted in sql/04_validation.sql).
WITH py AS (
    SELECT d.year, f.product_key, SUM(f.quantity) AS q, SUM(f.net_sales_usd) AS r
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.is_full_sales_year
    GROUP BY d.year, f.product_key
),
pairs AS (SELECT DISTINCT year AS y1, year - 1 AS y0 FROM py WHERE year - 1 IN (SELECT year FROM py)),
-- One row per (year pair, product) sold in either year of the pair.
clean AS (
    SELECT pr.y0, pr.y1, k.product_key,
           COALESCE(a.q, 0) AS q0, COALESCE(a.r, 0) AS r0, COALESCE(b.q, 0) AS q1, COALESCE(b.r, 0) AS r1
    FROM pairs pr
    JOIN (SELECT DISTINCT product_key FROM py) k ON TRUE
    LEFT JOIN py a ON a.year = pr.y0 AND a.product_key = k.product_key
    LEFT JOIN py b ON b.year = pr.y1 AND b.product_key = k.product_key
    WHERE a.q IS NOT NULL OR b.q IS NOT NULL
),
cont AS (
    SELECT y0, y1, SUM(q0) AS Q0c, SUM(q1) AS Q1c, SUM(r0) AS R0c, SUM(r0) / SUM(q0) AS P0bar
    FROM clean WHERE q0 > 0 AND q1 > 0 GROUP BY y0, y1
),
effects AS (
    SELECT c.y0, c.y1,
           SUM(CASE WHEN q0 > 0 AND q1 > 0 THEN q1 * (r1 / q1 - r0 / q0) ELSE 0 END)           AS price_effect,
           SUM(CASE WHEN q0 > 0 AND q1 > 0 THEN q1 * (r0 / q0) ELSE 0 END) - MAX(t.Q1c * t.P0bar) AS mix_effect,
           MAX((t.Q1c - t.Q0c) * t.P0bar)                                                         AS volume_effect,
           SUM(CASE WHEN q0 = 0 THEN r1 ELSE 0 END)                                               AS new_product_effect,
           -SUM(CASE WHEN q1 = 0 THEN r0 ELSE 0 END)                                              AS lost_product_effect,
           SUM(r0) AS net_sales_y0, SUM(r1) AS net_sales_y1,
           COUNT(*) FILTER (WHERE q0 = 0) AS new_products, COUNT(*) FILTER (WHERE q1 = 0) AS lost_products
    FROM clean c JOIN cont t ON t.y0 = c.y0 AND t.y1 = c.y1
    GROUP BY c.y0, c.y1
)
SELECT y0 AS base_year, y1 AS compare_year,
       ROUND(net_sales_y0, 2) AS net_sales_base, ROUND(net_sales_y1, 2) AS net_sales_compare,
       ROUND(net_sales_y1 - net_sales_y0, 2) AS net_sales_change,
       ROUND(price_effect, 2) AS price_effect, ROUND(volume_effect, 2) AS volume_effect,
       ROUND(mix_effect, 2) AS mix_effect, ROUND(new_product_effect, 2) AS new_product_effect,
       ROUND(lost_product_effect, 2) AS lost_product_effect,
       ROUND((net_sales_y1 - net_sales_y0) - (price_effect + volume_effect + mix_effect
             + new_product_effect + lost_product_effect), 6) AS reconciliation_residual,
       new_products, lost_products
FROM effects
ORDER BY y1;
