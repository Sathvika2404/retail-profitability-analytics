"""Run the full retail analytics pipeline end to end.

Steps
  1. data/raw/*.csv            (etl/download_data.py, checksum-verified)
  2. sql/01_staging.sql        typed staging tables
  3. sql/02_model.sql          star schema
  4. sql/03_analysis/*.sql     one result table per business question
  5. sql/04_validation.sql     data-quality + reconciliation checks (fails the run on errors)
  6. exports
       data/processed/*.parquet   star schema for Power BI (and Tableau/Excel)
       outputs/tables/*.csv       every analysis result
       outputs/results.json       headline metrics used by docs, website and the
                                  Power BI KPI reconciliation checklist

Usage:  python python/run_pipeline.py
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
DB_PATH = ROOT / "build" / "retail.duckdb"
MODEL_TABLES = ["dim_date", "dim_product", "dim_store", "dim_customer", "dim_currency", "fact_sales"]


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    sql = path.read_text(encoding="utf-8").replace("{raw}", RAW.as_posix())
    con.execute(sql)


def to_jsonable(v):
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return v


def table_records(con, name: str) -> list[dict]:
    rel = con.execute(f"SELECT * FROM {name}")
    cols = [d[0] for d in rel.description]
    return [{c: to_jsonable(v) for c, v in zip(cols, row)} for row in rel.fetchall()]


def build(db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    missing = [f for f in ("sales.csv", "orders.csv", "product.csv") if not (RAW / f).exists()]
    if missing:
        sys.exit(f"Raw data missing ({missing}). Run: python etl/download_data.py")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    run_sql_file(con, ROOT / "sql" / "01_staging.sql")
    run_sql_file(con, ROOT / "sql" / "02_model.sql")
    for f in sorted((ROOT / "sql" / "03_analysis").glob("a*.sql")):
        body = f.read_text(encoding="utf-8").strip().rstrip(";")
        con.execute(f"CREATE OR REPLACE TABLE {f.stem} AS {body}")
    run_sql_file(con, ROOT / "sql" / "04_validation.sql")
    return con


def export(con: duckdb.DuckDBPyConnection) -> dict:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "tables").mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{(PROCESSED / (t + '.parquet')).as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    analysis = sorted(p.stem for p in (ROOT / "sql" / "03_analysis").glob("a*.sql")) + ["validation_results"]
    for t in analysis:
        con.execute(f"COPY {t} TO '{(OUTPUTS / 'tables' / (t + '.csv')).as_posix()}' (HEADER, DELIMITER ',')")

    one = lambda q: to_jsonable(con.execute(q).fetchone()[0])
    results = {
        "generated_by": "python/run_pipeline.py",
        "source": "SQLBI Contoso Data Generator V2, ready-to-use CSV, 100K orders (MIT)",
        "data_profile": {
            "order_lines": one("SELECT COUNT(*) FROM fact_sales"),
            "orders": one("SELECT COUNT(DISTINCT order_key) FROM fact_sales"),
            "customers_with_orders": one("SELECT COUNT(DISTINCT customer_key) FROM fact_sales"),
            "products": one("SELECT COUNT(*) FROM dim_product"),
            "stores_incl_online": one("SELECT COUNT(*) FROM dim_store"),
            "first_order_date": one("SELECT MIN(order_date) FROM fact_sales"),
            "last_order_date": one("SELECT MAX(order_date) FROM fact_sales"),
            "currencies": one("SELECT COUNT(DISTINCT currency_code) FROM fact_sales"),
        },
        "totals_all_years": {
            "net_sales_usd": one("SELECT ROUND(SUM(net_sales_usd), 2) FROM fact_sales"),
            "gross_profit_usd": one("SELECT ROUND(SUM(gross_profit_usd), 2) FROM fact_sales"),
            "discounts_usd": one("SELECT ROUND(SUM(discount_usd), 2) FROM fact_sales"),
            "units": one("SELECT SUM(quantity) FROM fact_sales"),
        },
        "kpi_by_year": table_records(con, "a01_kpi_by_year"),
        "category_2025": table_records(con, "a03_category_performance"),
        "region_2025": table_records(con, "a04_regional_performance"),
        "discount_depth": table_records(con, "a05_discount_depth"),
        "pvm": table_records(con, "a06_price_volume_mix"),
        "pareto_summary": table_records(con, """(
            SELECT abc_class, COUNT(*) AS products, ROUND(SUM(gross_profit_2025), 2) AS gross_profit,
                   ROUND(COUNT(*) * 1.0 / MAX(products_sold), 6) AS share_of_products,
                   ROUND(SUM(gross_profit_2025) / (SELECT SUM(gross_profit_2025) FROM a07_product_pareto), 6) AS share_of_profit
            FROM a07_product_pareto GROUP BY abc_class ORDER BY abc_class)"""),
        "store_productivity_summary": table_records(con, """(
            SELECT COUNT(*) AS stores,
                   ROUND(MEDIAN(annualised_sales_per_m2), 2) AS median_sales_per_m2,
                   ROUND(MIN(annualised_sales_per_m2), 2) AS min_sales_per_m2,
                   ROUND(MAX(annualised_sales_per_m2), 2) AS max_sales_per_m2,
                   ROUND(quantile_cont(annualised_sales_per_m2, 0.25), 2) AS p25_sales_per_m2,
                   ROUND(quantile_cont(annualised_sales_per_m2, 0.75), 2) AS p75_sales_per_m2
            FROM a08_store_productivity)"""),
        "currency_all": table_records(con, "(SELECT * FROM a09_currency_adjusted WHERE currency_code = 'ALL')"),
        "currency_2025": table_records(con, "(SELECT * FROM a09_currency_adjusted WHERE year = 2025)"),
        "underperformers_count": one("SELECT COUNT(*) FROM a10_underperforming_products"),
        "underperformers_by_tier": table_records(con, "(SELECT review_tier, flags, COUNT(*) AS products, ROUND(SUM(net_sales_2025), 2) AS net_sales_2025 FROM a10_underperforming_products GROUP BY ALL ORDER BY flags DESC)"),
        "margin_exceptions": table_records(con, "a11_margin_exceptions")[0],
        "online_delivery": table_records(con, "a12_online_delivery"),
        "validation": table_records(con, "validation_results"),
    }
    (OUTPUTS / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> int:
    con = build()
    results = export(con)
    errors = [v for v in results["validation"] if v["severity"] == "error" and v["failures"] != 0]
    warns = [v for v in results["validation"] if v["severity"] == "warn" and v["failures"] != 0]
    for v in results["validation"]:
        mark = "PASS" if v["failures"] == 0 else ("WARN" if v["severity"] == "warn" else "FAIL")
        print(f"  [{mark}] {v['check_name']}: {v['failures']}")
    print(f"Validation: {len(results['validation']) - len(errors) - len(warns)} passed, "
          f"{len(warns)} warnings (documented), {len(errors)} errors")
    con.close()
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
