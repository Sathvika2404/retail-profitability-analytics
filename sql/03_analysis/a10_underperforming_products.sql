-- a10 — Underperforming product identification (2025 vs 2024).
-- Transparent, rule-based screen (not a model). A product is flagged when it was sold in
-- both years and meets AT LEAST TWO of three criteria:
--   F1 revenue decline: 2025 net sales down more than 20% vs 2024
--   F2 low margin:      2025 gross margin in the bottom quartile of its subcategory
--   F3 low contribution: class 'C' in the 2025 gross-profit Pareto (a07)
-- Tiers: 'Priority' = all three criteria, 'Watch' = two of three.
-- Output is a review list for category managers, not an automatic delisting decision.
WITH y AS (
    SELECT f.product_key, d.year, SUM(f.net_sales_usd) AS net_sales, SUM(f.gross_profit_usd) AS gross_profit
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.year IN (2024, 2025) GROUP BY ALL
),
both_years AS (
    SELECT c.product_key, c.net_sales AS ns25, c.gross_profit AS gp25, p.net_sales AS ns24,
           c.gross_profit / c.net_sales AS gm25
    FROM y c JOIN y p ON p.product_key = c.product_key AND p.year = 2024
    WHERE c.year = 2025
),
scored AS (
    SELECT b.*, pr.product_name, pr.category, pr.subcategory, pa.abc_class,
           (b.ns25 / b.ns24 - 1)                                                             AS yoy,
           PERCENT_RANK() OVER (PARTITION BY pr.subcategory ORDER BY b.gm25)                  AS margin_pct_rank
    FROM both_years b
    JOIN dim_product pr USING (product_key)
    JOIN a07_product_pareto pa USING (product_key)
)
SELECT product_key, product_name, category, subcategory,
       ROUND(ns24, 2) AS net_sales_2024, ROUND(ns25, 2) AS net_sales_2025, ROUND(yoy, 6) AS net_sales_yoy,
       ROUND(gm25, 6) AS gross_margin_2025, ROUND(margin_pct_rank, 4) AS margin_rank_in_subcategory,
       abc_class,
       (yoy < -0.20)              AS f1_revenue_decline,
       (margin_pct_rank <= 0.25)  AS f2_low_margin,
       (abc_class = 'C')          AS f3_low_contribution,
       ((yoy < -0.20)::INT + (margin_pct_rank <= 0.25)::INT + (abc_class = 'C')::INT) AS flags,
       CASE WHEN ((yoy < -0.20)::INT + (margin_pct_rank <= 0.25)::INT + (abc_class = 'C')::INT) = 3
            THEN 'Priority' ELSE 'Watch' END AS review_tier
FROM scored
WHERE ((yoy < -0.20)::INT + (margin_pct_rank <= 0.25)::INT + (abc_class = 'C')::INT) >= 2
ORDER BY flags DESC, gp25 ASC;
