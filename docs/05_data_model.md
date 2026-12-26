# 5. Data model and architecture

## Star schema

```mermaid
erDiagram
    dim_date     ||--o{ fact_sales : "date_key = order_date_key"
    dim_product  ||--o{ fact_sales : product_key
    dim_store    ||--o{ fact_sales : store_key
    dim_customer ||--o{ fact_sales : customer_key
    dim_currency ||--o{ fact_sales : currency_code

    fact_sales {
        bigint order_key PK
        int line_number PK
        int order_date_key FK
        int product_key FK
        int store_key FK
        bigint customer_key FK
        varchar currency_code FK
        int quantity
        decimal net_sales_usd
        decimal gross_profit_usd
        decimal discount_usd
        decimal net_sales_local
    }
    dim_date { int date_key PK  date date  int year  varchar year_month }
    dim_product { int product_key PK  varchar category  varchar subcategory  varchar brand }
    dim_store { int store_key PK  varchar channel  varchar country  int square_meters }
    dim_customer { bigint customer_key PK  varchar continent  varchar country  varchar age_band }
    dim_currency { varchar currency_code PK  varchar currency_name }
```

## Relationships (for Power BI)

| From (many) | To (one) | Cardinality | Cross-filter | Active |
|-------------|----------|-------------|--------------|--------|
| fact_sales[order_date_key] | dim_date[date_key] | Many-to-one | Single | Yes |
| fact_sales[product_key] | dim_product[product_key] | Many-to-one | Single | Yes |
| fact_sales[store_key] | dim_store[store_key] | Many-to-one | Single | Yes |
| fact_sales[customer_key] | dim_customer[customer_key] | Many-to-one | Single | Yes |
| fact_sales[currency_code] | dim_currency[currency_code] | Many-to-one | Single | Yes |

*Optional:* add an **inactive** relationship on delivery date (`fact_sales[delivery_date]` → `dim_date[date]`) and use it with `USERELATIONSHIP` for delivery-based reporting.

## Why a star schema?
- **Filter propagation is predictable.** Dimensions filter the fact table in one direction, so measures behave the same on every visual.
- **Time intelligence needs a proper date table.** `dim_date` is contiguous, covers full years, and gets marked as the date table.
- **Performance and size.** Text attributes are stored once per product or store, not repeated on 224K rows.
- **The grain is explicit.** One row is one order line, so every additive measure is a simple `SUM` and order counts use `DISTINCTCOUNT(order_key)`.

## Why no separate order-header fact?
Order-level attributes (date, store, customer, currency) are identical on every line of an order (validated), so they're carried on the line fact. AOV is computed as net sales ÷ distinct orders. A header fact would add a second fact table and a bridge without answering any extra question.

## Pipeline architecture
See the flowchart in the [README](../README.md#architecture). DuckDB is used as an embedded analytical engine: no server, and the SQL ports directly to Snowflake or SQL Server. Dialect notes are in [11_technical_decisions.md](11_technical_decisions.md).
