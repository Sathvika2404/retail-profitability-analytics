# 4. Cleaning and transformation process

| Step | Where | What | Why |
|------|-------|------|-----|
| 1 | `etl/download_data.py` | Download `csv-100k.7z`, verify SHA-256 `f05a4a90…944b`, reject unexpected files, extract | Byte-identical input on every run; tamper or corruption check |
| 2 | `01_staging.sql` | Read every column as text (`all_varchar`), then `CAST` explicitly | Type errors fail loudly instead of being auto-guessed |
| 3 | `01_staging.sql` | Prices and costs as `DECIMAL(18,6)`; FX rates as `DECIMAL(18,6)` | Exact money arithmetic at the source's precision (see DQ finding 1) |
| 4 | `01_staging.sql` | `TRIM` text, convert empty strings to `NULL` (`close_date`, `square_meters`, `status`) | Blank ≠ value; enables correct NULL logic |
| 5 | `01_staging.sql` | Drop personal customer attributes | Data minimisation |
| 6 | `02_model.sql` | Build dimensions: channel, cleaned `store_status`, `dq_status_inferred`, `age_band`, date sort keys, `is_full_sales_year` | Business-friendly attributes; partial-year flag |
| 7 | `02_model.sql` | Build `fact_sales` at line grain with derived measures: gross sales, discount, net sales, COGS, gross profit, discount %, local-currency sales, delivery days, below-cost flag | Measures computed once and consistently, not separately in each report |
| 8 | `04_validation.sql` | 26 checks; the run fails on any `error` | Quality gate |
| 9 | `run_pipeline.py` | Export the star schema to Parquet (ZSTD) and analysis tables to CSV | Power BI imports Parquet natively; CSV for review |

## Design choices
- **Why not use `sales.csv` alone?** It's a denormalised convenience file. `orders` + `orderrows` are the header/detail source of truth. The pipeline builds from `sales.csv` but **proves** it's identical to header + detail (checks 11–12), so the cheaper path is safe.
- **Why compute measures in SQL and DAX both?** Line-level amounts live in the fact table, so DAX measures stay simple sums. Ratios and time intelligence are computed in DAX at query time, because a stored ratio can't be re-aggregated correctly.
- **Loss-making lines** are flagged (`is_below_cost`) and reviewed as business exceptions, never deleted. There are none in this dataset.
