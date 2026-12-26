-- =============================================================================
-- 01_staging.sql — typed staging layer over the raw Contoso CSV files
-- Engine: DuckDB (ANSI SQL; Snowflake/T-SQL differences noted in docs/11_technical_decisions.md)
-- The pipeline replaces {raw} with the absolute path to data/raw.
-- Staging rules: explicit types, trimmed text, snake_case names, no business logic.
-- =============================================================================

CREATE OR REPLACE TABLE stg_sales AS
SELECT
    CAST(OrderKey     AS BIGINT)        AS order_key,
    CAST(LineNumber   AS INTEGER)       AS line_number,
    CAST(OrderDate    AS DATE)          AS order_date,
    CAST(DeliveryDate AS DATE)          AS delivery_date,
    CAST(CustomerKey  AS BIGINT)        AS customer_key,
    CAST(StoreKey     AS INTEGER)       AS store_key,
    CAST(ProductKey   AS INTEGER)       AS product_key,
    CAST(Quantity     AS INTEGER)       AS quantity,
    CAST(UnitPrice    AS DECIMAL(18,6)) AS unit_price_usd,   -- list price on the order line, USD (source has up to 6 dp)
    CAST(NetPrice     AS DECIMAL(18,6)) AS net_price_usd,    -- price actually charged, USD
    CAST(UnitCost     AS DECIMAL(18,6)) AS unit_cost_usd,
    TRIM(CurrencyCode)                  AS currency_code,    -- currency the customer paid in
    CAST(ExchangeRate AS DECIMAL(18,6)) AS usd_to_local_rate
FROM read_csv('{raw}/sales.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_orders AS
SELECT CAST(OrderKey AS BIGINT) AS order_key, CAST(CustomerKey AS BIGINT) AS customer_key,
       CAST(StoreKey AS INTEGER) AS store_key, CAST(OrderDate AS DATE) AS order_date,
       CAST(DeliveryDate AS DATE) AS delivery_date, TRIM(CurrencyCode) AS currency_code
FROM read_csv('{raw}/orders.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_order_rows AS
SELECT CAST(OrderKey AS BIGINT) AS order_key, CAST(LineNumber AS INTEGER) AS line_number,
       CAST(ProductKey AS INTEGER) AS product_key, CAST(Quantity AS INTEGER) AS quantity,
       CAST(UnitPrice AS DECIMAL(18,6)) AS unit_price_usd, CAST(NetPrice AS DECIMAL(18,6)) AS net_price_usd,
       CAST(UnitCost AS DECIMAL(18,6)) AS unit_cost_usd
FROM read_csv('{raw}/orderrows.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_product AS
SELECT CAST(ProductKey AS INTEGER) AS product_key, TRIM(ProductCode) AS product_code,
       TRIM(ProductName) AS product_name, TRIM(Manufacturer) AS manufacturer, TRIM(Brand) AS brand,
       TRIM(Color) AS color, CAST(Cost AS DECIMAL(18,4)) AS current_cost_usd,
       CAST(Price AS DECIMAL(18,4)) AS current_list_price_usd,
       CAST(CategoryKey AS INTEGER) AS category_key, TRIM(CategoryName) AS category,
       CAST(SubCategoryKey AS INTEGER) AS subcategory_key, TRIM(SubCategoryName) AS subcategory
FROM read_csv('{raw}/product.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_store AS
SELECT CAST(StoreKey AS INTEGER) AS store_key, CAST(StoreCode AS INTEGER) AS store_code,
       TRIM(CountryCode) AS country_code, TRIM(CountryName) AS country, TRIM(State) AS state_region,
       CAST(OpenDate AS DATE) AS open_date, CAST(NULLIF(CloseDate, '') AS DATE) AS close_date,
       TRIM(Description) AS store_name, CAST(NULLIF(SquareMeters, '') AS INTEGER) AS square_meters,
       NULLIF(TRIM(Status), '') AS status_raw
FROM read_csv('{raw}/store.csv', header = true, all_varchar = true);

-- Customer: geography and age only. Name, street address, birthday, company,
-- vehicle, occupation and coordinates are deliberately NOT staged (data minimisation:
-- they are synthetic, but no analysis here needs personal attributes).
CREATE OR REPLACE TABLE stg_customer AS
SELECT CAST(CustomerKey AS BIGINT) AS customer_key, TRIM(Continent) AS continent,
       TRIM(CountryFull) AS country, TRIM(StateFull) AS state_region, TRIM(City) AS city,
       TRIM(Gender) AS gender, CAST(Age AS INTEGER) AS age
FROM read_csv('{raw}/customer.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_date AS
SELECT CAST(Date AS DATE) AS date, CAST(DateKey AS INTEGER) AS date_key, CAST(Year AS INTEGER) AS year,
       TRIM(Quarter) AS quarter, CAST(MonthNumber AS INTEGER) AS month_number, TRIM(Month) AS month_name,
       TRIM(MonthShort) AS month_short, TRIM(DayofWeek) AS day_of_week,
       CAST(DayofWeekNumber AS INTEGER) AS day_of_week_number, CAST(WorkingDay AS INTEGER) = 1 AS is_working_day
FROM read_csv('{raw}/date.csv', header = true, all_varchar = true);

CREATE OR REPLACE TABLE stg_fx AS
SELECT CAST(Date AS DATE) AS rate_date, TRIM(FromCurrency) AS from_currency,
       TRIM(ToCurrency) AS to_currency, CAST(Exchange AS DECIMAL(18,6)) AS rate
FROM read_csv('{raw}/currencyexchange.csv', header = true, all_varchar = true);
