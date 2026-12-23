-- =============================================================================
-- 04_validation.sql — automated data-quality and reconciliation checks.
-- Each row is one check; `failures` must be 0 for the build to pass
-- (enforced by tests/test_pipeline.py). `severity`: error = stop, warn = document.
-- =============================================================================
CREATE OR REPLACE TABLE validation_results AS
SELECT * FROM (
    -- ---------- completeness & uniqueness
    SELECT 'fact grain unique (order_key, line_number)' AS check_name, 'error' AS severity,
           (SELECT COUNT(*) - COUNT(DISTINCT (order_key, line_number)) FROM fact_sales) AS failures
    UNION ALL SELECT 'fact row count = staged sales rows', 'error',
           ABS((SELECT COUNT(*) FROM fact_sales) - (SELECT COUNT(*) FROM stg_sales))
    UNION ALL SELECT 'every sales line has an order header', 'error',
           (SELECT COUNT(*) FROM stg_sales s ANTI JOIN stg_orders o USING (order_key))
    UNION ALL SELECT 'every order header has at least one line', 'error',
           (SELECT COUNT(*) FROM stg_orders o ANTI JOIN stg_sales s USING (order_key))
    -- ---------- referential integrity (fact → dimensions)
    UNION ALL SELECT 'fact.product_key in dim_product', 'error',
           (SELECT COUNT(*) FROM fact_sales f ANTI JOIN dim_product USING (product_key))
    UNION ALL SELECT 'fact.store_key in dim_store', 'error',
           (SELECT COUNT(*) FROM fact_sales f ANTI JOIN dim_store USING (store_key))
    UNION ALL SELECT 'fact.customer_key in dim_customer', 'error',
           (SELECT COUNT(*) FROM fact_sales f ANTI JOIN dim_customer USING (customer_key))
    UNION ALL SELECT 'fact.order_date_key in dim_date', 'error',
           (SELECT COUNT(*) FROM fact_sales f ANTI JOIN dim_date d ON d.date_key = f.order_date_key)
    UNION ALL SELECT 'fact.currency_code in dim_currency', 'error',
           (SELECT COUNT(*) FROM fact_sales f ANTI JOIN dim_currency USING (currency_code))
    UNION ALL SELECT 'dimension keys unique (product, store, customer, date)', 'error',
           (SELECT (SELECT COUNT(*) - COUNT(DISTINCT product_key) FROM dim_product)
                 + (SELECT COUNT(*) - COUNT(DISTINCT store_key) FROM dim_store)
                 + (SELECT COUNT(*) - COUNT(DISTINCT customer_key) FROM dim_customer)
                 + (SELECT COUNT(*) - COUNT(DISTINCT date_key) FROM dim_date))
    -- ---------- header / line consistency (sales.csv vs orders.csv + orderrows.csv)
    UNION ALL SELECT 'sales lines match order rows (qty, prices, cost)', 'error',
           (SELECT COUNT(*) FROM stg_sales s JOIN stg_order_rows r USING (order_key, line_number)
             WHERE s.quantity <> r.quantity OR s.net_price_usd <> r.net_price_usd
                OR s.unit_price_usd <> r.unit_price_usd OR s.unit_cost_usd <> r.unit_cost_usd
                OR s.product_key <> r.product_key)
    UNION ALL SELECT 'every sales line exists in order rows and vice versa', 'error',
           (SELECT (SELECT COUNT(*) FROM stg_sales s ANTI JOIN stg_order_rows r USING (order_key, line_number))
                 + (SELECT COUNT(*) FROM stg_order_rows r ANTI JOIN stg_sales s USING (order_key, line_number)))
    UNION ALL SELECT 'sales lines match order header (date, customer, store, currency)', 'error',
           (SELECT COUNT(*) FROM stg_sales s JOIN stg_orders o USING (order_key)
             WHERE s.order_date <> o.order_date OR s.customer_key <> o.customer_key
                OR s.store_key <> o.store_key OR s.currency_code <> o.currency_code
                OR s.delivery_date <> o.delivery_date)
    -- ---------- value rules
    UNION ALL SELECT 'quantity > 0 and prices > 0', 'error',
           (SELECT COUNT(*) FROM fact_sales WHERE quantity <= 0 OR unit_price_usd <= 0 OR net_price_usd <= 0 OR unit_cost_usd <= 0)
    UNION ALL SELECT 'net price <= list price (no negative discounts)', 'error',
           (SELECT COUNT(*) FROM fact_sales WHERE net_price_usd > unit_price_usd)
    UNION ALL SELECT 'delivery date >= order date', 'error',
           (SELECT COUNT(*) FROM fact_sales WHERE delivery_date < order_date)
    UNION ALL SELECT 'orders fall inside store open/close dates', 'error',
           (SELECT COUNT(*) FROM fact_sales f JOIN dim_store s USING (store_key)
             WHERE f.order_date < s.open_date OR (s.close_date IS NOT NULL AND f.order_date > s.close_date))
    UNION ALL SELECT 'exchange rate matches FX table (USD→order currency, order date)', 'error',
           (SELECT COUNT(*) FROM stg_sales s LEFT JOIN stg_fx x
              ON x.rate_date = s.order_date AND x.from_currency = 'USD' AND x.to_currency = s.currency_code
             WHERE x.rate IS NULL OR ABS(x.rate - s.usd_to_local_rate) > 0.000001)
    -- ---------- business exceptions (documented, not failures of the data)
    UNION ALL SELECT 'EXCEPTION lines sold below cost (review list, see a11)', 'warn',
           (SELECT COUNT(*) FROM fact_sales WHERE is_below_cost)
    UNION ALL SELECT 'DQ store has close date but blank status (inferred Closed)', 'warn',
           (SELECT COUNT(*) FROM dim_store WHERE dq_status_inferred)
    -- ---------- metric reconciliation
    UNION ALL SELECT 'discounts above 15% (outside documented bands; review band edges)', 'warn',
           (SELECT COUNT(*) FROM fact_sales WHERE ROUND(discount_pct, 6) > 0.15)
    UNION ALL SELECT 'gross sales - discounts = net sales (to the cent)', 'error',
           (SELECT (ABS(SUM(gross_sales_usd) - SUM(discount_usd) - SUM(net_sales_usd)) > 0.01)::INT FROM fact_sales)
    UNION ALL SELECT 'net sales - COGS = gross profit (to the cent)', 'error',
           (SELECT (ABS(SUM(net_sales_usd) - SUM(cogs_usd) - SUM(gross_profit_usd)) > 0.01)::INT FROM fact_sales)
    UNION ALL SELECT 'a01 yearly net sales sum = fact total', 'error',
           (SELECT (ABS((SELECT SUM(net_sales) FROM a01_kpi_by_year) - (SELECT SUM(net_sales_usd) FROM fact_sales)) > 0.10)::INT)
    UNION ALL SELECT 'a02 monthly net sales sum = fact total', 'error',
           (SELECT (ABS((SELECT SUM(net_sales) FROM a02_monthly_trend) - (SELECT SUM(net_sales_usd) FROM fact_sales)) > 0.50)::INT)
    UNION ALL SELECT 'a06 PVM effects sum to net-sales change (every year pair)', 'error',
           (SELECT COUNT(*) FROM a06_price_volume_mix WHERE ABS(reconciliation_residual) > 0.01)
    UNION ALL SELECT 'a07 Pareto cumulative share ends at 100%', 'error',
           (SELECT (ABS(MAX(cum_profit_share) - 1) > 0.000001)::INT FROM a07_product_pareto)
    UNION ALL SELECT 'a09 constant-currency: USD currency has zero FX impact', 'error',
           (SELECT COUNT(*) FROM a09_currency_adjusted WHERE currency_code = 'USD' AND ABS(fx_impact_pts) > 0.000001)
) t;
