// dim_store: source data/processed/dim_store.parquet (types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_store.parquet"))
in
    Source
