// dim_currency: source data/processed/dim_currency.parquet (types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_currency.parquet"))
in
    Source
