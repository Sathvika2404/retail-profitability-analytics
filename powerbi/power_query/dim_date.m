// dim_date: source data/processed/dim_date.parquet (types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_date.parquet"))
in
    Source
// After loading: Table tools > Mark as date table > Date column = date.
// Sort month_name by month_number, and year_month by year_month_number.
