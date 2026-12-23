-- a05 — Discount-depth profitability (all full years 2017–2025).
-- DESCRIPTIVE ONLY: discounts in this data were not randomly assigned, so differences
-- between bands are associations, not evidence that discounts caused extra sales.
WITH lines AS (
    SELECT f.*, p.category,
           CASE WHEN f.discount_pct = 0      THEN '0. No discount'
                WHEN f.discount_pct <= 0.05  THEN '1. 0–5%'
                WHEN f.discount_pct <= 0.10  THEN '2. 5–10%'
                WHEN f.discount_pct <= 0.15  THEN '3. 10–15%'
                ELSE                               '4. Over 15%' END AS discount_band
    FROM fact_sales f
    JOIN dim_product p USING (product_key)
    JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE d.is_full_sales_year
)
SELECT discount_band,
       COUNT(*)                                                        AS order_lines,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 6)                AS share_of_lines,
       ROUND(SUM(net_sales_usd), 2)                                    AS net_sales,
       ROUND(SUM(net_sales_usd) / SUM(SUM(net_sales_usd)) OVER (), 6)  AS share_of_net_sales,
       ROUND(SUM(discount_usd), 2)                                     AS discount_cost,
       ROUND(AVG(discount_pct), 6)                                     AS avg_discount_pct,
       ROUND(SUM(gross_profit_usd) / SUM(net_sales_usd), 6)            AS gross_margin_pct,
       ROUND(SUM(gross_profit_usd) / SUM(gross_sales_usd), 6)          AS profit_per_list_dollar,
       ROUND(AVG(quantity), 4)                                         AS avg_units_per_line
FROM lines
GROUP BY discount_band
ORDER BY discount_band;
