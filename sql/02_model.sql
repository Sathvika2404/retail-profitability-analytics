-- =============================================================================
-- 02_model.sql — star schema (Kimball-style) for Power BI and SQL analysis
--
--   fact_sales  (grain: one order line)  →  dim_date, dim_product, dim_store,
--                                            dim_customer, dim_currency
--
-- All relationships are many-to-one from fact to dimension, single direction.
-- Monetary columns are stored in USD (the source's reporting currency) plus a
-- local-currency net sales column for currency-adjusted analysis.
-- =============================================================================

-- ---------- dim_date: full calendar (2016-01-01 … 2026-12-31), one row per day
CREATE OR REPLACE TABLE dim_date AS
SELECT
    date_key,
    date,
    year,
    quarter,
    year || '-' || quarter                                  AS year_quarter,
    month_number,
    month_name,
    month_short,
    strftime(date, '%Y-%m')                                  AS year_month,
    year * 100 + month_number                                AS year_month_number,   -- sort key
    day_of_week,
    day_of_week_number,
    is_working_day,
    -- Contoso sales start 2016-05-18; 2016 is a partial year and excluded from YoY headlines.
    (year BETWEEN 2017 AND 2025)                              AS is_full_sales_year
FROM stg_date;

-- ---------- dim_product
CREATE OR REPLACE TABLE dim_product AS
SELECT product_key, product_code, product_name, brand, manufacturer, color,
       category_key, category, subcategory_key, subcategory,
       current_list_price_usd, current_cost_usd
FROM stg_product;

-- ---------- dim_store: adds channel and a cleaned status
CREATE OR REPLACE TABLE dim_store AS
SELECT
    store_key,
    store_code,
    CASE WHEN store_key = 999999 THEN 'Online' ELSE 'Physical store' END       AS channel,
    country,
    country_code,
    state_region,
    store_name,
    open_date,
    close_date,
    square_meters,                                     -- NULL for the online store
    status_raw,
    CASE
        WHEN status_raw IS NOT NULL THEN status_raw    -- 'Closed' or 'Restructured'
        WHEN close_date IS NOT NULL THEN 'Closed'      -- DQ fix: close date present, status blank (see docs/03)
        ELSE 'Open'
    END                                                                       AS store_status,
    (status_raw IS NULL AND close_date IS NOT NULL)                           AS dq_status_inferred
FROM stg_store;

-- ---------- dim_customer: geography + age band only (no personal attributes)
CREATE OR REPLACE TABLE dim_customer AS
SELECT
    customer_key, continent, country, state_region, city, gender, age,
    CASE WHEN age < 25 THEN '18-24' WHEN age < 35 THEN '25-34' WHEN age < 45 THEN '35-44'
         WHEN age < 55 THEN '45-54' WHEN age < 65 THEN '55-64' ELSE '65+' END AS age_band
FROM stg_customer;

-- ---------- dim_currency
CREATE OR REPLACE TABLE dim_currency AS
SELECT * FROM (VALUES
    ('USD', 'US Dollar'), ('EUR', 'Euro'), ('GBP', 'British Pound'),
    ('CAD', 'Canadian Dollar'), ('AUD', 'Australian Dollar')
) AS t(currency_code, currency_name);

-- ---------- fact_sales: one row per order line
CREATE OR REPLACE TABLE fact_sales AS
SELECT
    s.order_key,
    s.line_number,
    CAST(strftime(s.order_date, '%Y%m%d') AS INTEGER)            AS order_date_key,
    s.order_date,
    s.delivery_date,
    s.customer_key,
    s.store_key,
    s.product_key,
    s.currency_code,
    s.quantity,
    s.unit_price_usd,
    s.net_price_usd,
    s.unit_cost_usd,
    s.quantity * s.unit_price_usd                                AS gross_sales_usd,     -- at list price
    s.quantity * (s.unit_price_usd - s.net_price_usd)            AS discount_usd,
    s.quantity * s.net_price_usd                                 AS net_sales_usd,       -- "Revenue"
    s.quantity * s.unit_cost_usd                                 AS cogs_usd,
    s.quantity * (s.net_price_usd - s.unit_cost_usd)             AS gross_profit_usd,
    CAST(1 - s.net_price_usd / s.unit_price_usd AS DECIMAL(9,6)) AS discount_pct,
    s.usd_to_local_rate,
    CAST(s.quantity * s.net_price_usd * s.usd_to_local_rate AS DECIMAL(18,6)) AS net_sales_local,
    date_diff('day', s.order_date, s.delivery_date)              AS delivery_days,
    (s.net_price_usd < s.unit_cost_usd)                          AS is_below_cost       -- business exception flag
FROM stg_sales s;
