# 2. Data dictionary

The source is SQLBI Contoso V2, CSV, 100K-order tier (MIT). The model is built by `sql/02_model.sql`. Monetary amounts are in **USD** unless the name ends in `_local`.

## fact_sales: grain is one order line (223,974 rows)

| Column | Type | Description |
|--------|------|-------------|
| order_key, line_number | BIGINT, INT | Composite primary key |
| order_date_key | INT (yyyymmdd) | → dim_date.date_key |
| order_date, delivery_date | DATE | Delivery is same day for store orders and 0–17 days for online |
| customer_key | BIGINT | → dim_customer |
| store_key | INT | → dim_store (999999 = Online) |
| product_key | INT | → dim_product |
| currency_code | VARCHAR | → dim_currency; the currency the customer paid in |
| quantity | INT | Units (1–10) |
| unit_price_usd | DECIMAL(18,6) | List price on the order line. This is the historical price, not the product table's current price |
| net_price_usd | DECIMAL(18,6) | Price charged after discount |
| unit_cost_usd | DECIMAL(18,6) | Unit cost on the order line |
| gross_sales_usd | DECIMAL | quantity × unit_price_usd |
| discount_usd | DECIMAL | quantity × (unit_price_usd − net_price_usd) |
| **net_sales_usd** | DECIMAL | quantity × net_price_usd. This is **"Revenue" / "Net sales"** |
| cogs_usd | DECIMAL | quantity × unit_cost_usd |
| gross_profit_usd | DECIMAL | net_sales_usd − cogs_usd |
| discount_pct | DECIMAL(9,6) | 1 − net_price / unit_price |
| usd_to_local_rate | DECIMAL(18,6) | USD → currency_code rate on the order date |
| net_sales_local | DECIMAL(18,6) | net_sales_usd × usd_to_local_rate |
| delivery_days | INT | delivery_date − order_date |
| is_below_cost | BOOLEAN | net_price < unit_cost (business-exception flag) |

## dim_date (4,018 rows, 2016-01-01 → 2026-12-31)
`date_key` (PK), `date`, `year`, `quarter`, `year_quarter`, `month_number`, `month_name`, `month_short`, `year_month`, `year_month_number` (sort key), `day_of_week`, `day_of_week_number`, `is_working_day`, `is_full_sales_year` (2017–2025). Mark this as the **Date table** in Power BI.

## dim_product (2,517 rows)
`product_key` (PK), `product_code`, `product_name`, `brand` (11), `manufacturer`, `color`, `category_key`, `category` (8), `subcategory_key`, `subcategory` (32), `current_list_price_usd` and `current_cost_usd`. The last two are today's catalogue values; use the fact table's line prices for any historical analysis.

## dim_store (74 rows)
`store_key` (PK), `store_code`, `channel` (Physical store / Online), `country`, `country_code`, `state_region`, `store_name`, `open_date`, `close_date`, `square_meters` (NULL for Online), `status_raw` (source), `store_status` (cleaned: Open / Closed / Restructured), `dq_status_inferred` (TRUE where status was inferred from close_date).

## dim_customer (104,990 rows)
`customer_key` (PK), `continent`, `country`, `state_region`, `city`, `gender`, `age`, `age_band`.
**Excluded on purpose:** name, street address, birthday, company, occupation, vehicle and coordinates. No analysis needs them, so they never enter the model.

## dim_currency (5 rows)
`currency_code` (PK), `currency_name`.

## Analysis outputs (`outputs/tables/`)

| Table | Grain | Question |
|-------|-------|----------|
| a01_kpi_by_year | year | Headline KPIs and YoY |
| a02_monthly_trend | month | MoM / YoY trend |
| a03_category_performance | category | 2025 vs 2024 by category |
| a04_regional_performance | selling country / Online | 2025 vs 2024 by region |
| a05_discount_depth | discount band | Margin and units per line by discount depth |
| a05b_discount_depth_by_category | category × band | The same, controlling for category |
| a06_price_volume_mix | year pair | Revenue bridge |
| a07_product_pareto | product | 2025 profit contribution, ABC class |
| a08_store_productivity | store | 2025 annualised sales and profit per m² |
| a09_currency_adjusted | year × currency | Constant-currency growth, FX impact |
| a10_underperforming_products | product | Rule-based review list (Priority / Watch) |
| a11_margin_exceptions | single row | Line-margin distribution, below-cost count |
| a12_online_delivery | year | Online order-to-delivery days |
| validation_results | check | Data-quality and reconciliation results |
