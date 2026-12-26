# Technical decisions explained

| Decision | Alternatives considered | Why this choice |
|----------|------------------------|-----------------|
| **DuckDB** as the SQL engine | SQL Server (installed locally), PostgreSQL, SQLite | No server to manage. It reads CSV and Parquet directly, is very fast on analytics, and its SQL is close to ANSI and Snowflake, so the queries port easily. |
| **Star schema** at order-line grain | One flat table; separate order-header fact | Predictable filtering in Power BI, small model, simple `SUM` measures. Header attributes are proven identical on every line, so a second fact table adds nothing. |
| **Build from `sales.csv`** | `orders` + `orderrows` join | Fewer joins. Equivalence to header + detail is *proven* by validation checks 11–12. |
| **`DECIMAL(18,6)`** for money | `DOUBLE`, `DECIMAL(18,4)` | Exact arithmetic at the source's precision. A test proved 4 dp loses money. |
| **Line prices, not product-table prices** | `dim_product.current_list_price_usd` | The product table holds *today's* price. Historical lines differ by 0.6–2.5×. |
| **Ratios computed at query time** (SQL and DAX) | Store margin % in the fact table | A stored ratio can't be re-aggregated (the average of ratios ≠ the ratio of sums). |
| **Online as its own "region"** | Assign online orders to customer country | Store country is the selling unit managers are accountable for. A customer-country view is a separate cut. |
| **Annualise store productivity by days open** | Divide by 365 for everyone | Stores that open or close mid-year would otherwise look artificially weak. |
| **Constant currency at prior-year average rate** | Budget rate, spot rate | Common practice in management reporting, needs no external data, and is easy to explain. |
| **Rule-based underperformer screen** | Clustering or an ML model | Transparent, adjustable and explainable to a category manager. A model would be harder to justify for a review list. |
| **Exclude returns** rather than simulate them | A synthetic returns table | Simulated returns would produce "findings" with no basis in data. |
| **Independent pandas tests** | SQL checks only | Two languages agreeing is much stronger evidence than a query checking itself. |
| **Parquet** for Power BI | CSV | Typed, compressed (fact table 6.3 MB), and native in Power BI (`Parquet.Document`). |

## SQL dialect notes (DuckDB → SQL Server (T-SQL) → Snowflake)

| Feature used | DuckDB | SQL Server (your course) | Snowflake |
|--------------|--------|--------------------------|-----------|
| Read CSV | `read_csv('f.csv')` | `BULK INSERT` / `OPENROWSET` | `COPY INTO … FROM @stage` |
| Date difference | `date_diff('day', a, b)` | `DATEDIFF(day, a, b)` | `DATEDIFF('day', a, b)` |
| Format date | `strftime(d, '%Y-%m')` | `FORMAT(d, 'yyyy-MM')` | `TO_CHAR(d, 'YYYY-MM')` |
| Anti join | `ANTI JOIN` | `WHERE NOT EXISTS (…)` | `WHERE NOT EXISTS (…)` |
| Group by all | `GROUP BY ALL` | list the columns | `GROUP BY ALL` (supported) |
| Filtered aggregate | `COUNT(*) FILTER (WHERE x)` | `SUM(CASE WHEN x THEN 1 ELSE 0 END)` | `COUNT_IF(x)` |
| Median / percentile | `quantile_cont(x, 0.5)` | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x) OVER ()` | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x)` |
| Greatest / least | `GREATEST`, `LEAST` | `GREATEST`/`LEAST` (SQL Server 2022+) | `GREATEST`, `LEAST` |
| Boolean to int | `x::INT` | `CASE WHEN x THEN 1 ELSE 0 END` (no boolean type) | `x::INT` / `IFF(x,1,0)` |
| Window functions | Same in all three: `LAG`, `SUM() OVER`, `PERCENT_RANK`, `NTILE`, `ROW_NUMBER` | | |

**Exercise:** rewrite `a01_kpi_by_year.sql` in T-SQL and run it on your local SQL Server 2025 against `fact_sales` loaded from Parquet or CSV.
