-- a11 — Margin exception review (all years).
-- Lines sold below cost are treated as BUSINESS EXCEPTIONS to investigate
-- (clearance, pricing error, promotion), not as invalid records to delete.
-- This summarises the line-level gross-margin distribution and counts exceptions.
SELECT
    COUNT(*)                                                                 AS order_lines,
    COUNT(*) FILTER (WHERE is_below_cost)                                    AS lines_below_cost,
    COUNT(*) FILTER (WHERE gross_profit_usd / net_sales_usd < 0.30)          AS lines_margin_below_30pct,
    ROUND(MIN(gross_profit_usd / net_sales_usd), 6)                          AS min_line_margin,
    ROUND(quantile_cont(gross_profit_usd / net_sales_usd, 0.01), 6)          AS p01_line_margin,
    ROUND(quantile_cont(gross_profit_usd / net_sales_usd, 0.50), 6)          AS median_line_margin,
    ROUND(MAX(gross_profit_usd / net_sales_usd), 6)                          AS max_line_margin
FROM fact_sales;
