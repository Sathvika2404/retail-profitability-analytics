// dim_product: source data/processed/dim_product.parquet (types are preserved from Parquet)
let
    Source = Parquet.Document(File.Contents(DataFolder & "dim_product.parquet"))
in
    Source
