// dim_product: source data/processed/dim_product.parquet
// Prices arrive as Parquet DECIMAL(18,4); convert to Decimal Number (type number) so
// Power BI does not round them to Fixed Decimal.
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_product.parquet")),
    Typed  = Table.TransformColumnTypes(Source, {
                {"current_list_price_usd", type number}, {"current_cost_usd", type number}})
in
    Typed
