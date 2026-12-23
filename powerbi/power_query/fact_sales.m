// fact_sales — one row per order line. Source: data\processed\fact_sales.parquet
let
    Source      = Parquet.Document(File.Contents(DataFolder & "fact_sales.parquet")),
    // Money columns as Decimal Number (NOT Fixed Decimal: source prices carry 6 decimals)
    Typed       = Table.TransformColumnTypes(Source, {
                    {"order_key", Int64.Type}, {"line_number", Int64.Type}, {"order_date_key", Int64.Type},
                    {"order_date", type date}, {"delivery_date", type date},
                    {"customer_key", Int64.Type}, {"store_key", Int64.Type}, {"product_key", Int64.Type},
                    {"currency_code", type text}, {"quantity", Int64.Type},
                    {"unit_price_usd", type number}, {"net_price_usd", type number}, {"unit_cost_usd", type number},
                    {"gross_sales_usd", type number}, {"discount_usd", type number}, {"net_sales_usd", type number},
                    {"cogs_usd", type number}, {"gross_profit_usd", type number}, {"discount_pct", type number},
                    {"usd_to_local_rate", type number}, {"net_sales_local", type number},
                    {"delivery_days", Int64.Type}, {"is_below_cost", type logical}}),
    // Discount band — identical boundaries to sql/03_analysis/a05_discount_depth.sql
    Rounded     = Table.TransformColumns(Typed, {{"discount_pct", each Number.Round(_, 6), type number}}),
    WithBand    = Table.AddColumn(Rounded, "discount_band", each
                    if [discount_pct] = 0 then "0. No discount"
                    else if [discount_pct] <= 0.05 then "1. 0–5%"
                    else if [discount_pct] <= 0.10 then "2. 5–10%"
                    else if [discount_pct] <= 0.15 then "3. 10–15%"
                    else "4. Over 15%", type text)
in
    WithBand
