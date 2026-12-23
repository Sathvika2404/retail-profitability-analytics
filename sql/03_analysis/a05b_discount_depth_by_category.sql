-- a05b — Discount depth within each category (controls for category mix).
-- Same caveat as a05: association, not causation.
WITH lines AS (
    SELECT f.*, p.category,
           CASE WHEN f.discount_pct = 0 THEN '0. No discount' WHEN f.discount_pct <= 0.05 THEN '1. 0–5%'
                WHEN f.discount_pct <= 0.10 THEN '2. 5–10%'
                WHEN f.discount_pct <= 0.15 THEN '3. 10–15%' ELSE '4. Over 15%' END AS discount_band
    FROM fact_sales f JOIN dim_product p USING (product_key)
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.is_full_sales_year
)
SELECT category, discount_band, COUNT(*) AS order_lines,
       ROUND(SUM(gross_profit_usd) / SUM(net_sales_usd), 6) AS gross_margin_pct,
       ROUND(AVG(quantity), 4)                               AS avg_units_per_line
FROM lines GROUP BY category, discount_band ORDER BY category, discount_band;
