"""Generate powerbi/KPI_RECONCILIATION_CHECKLIST.md with expected values computed in SQL.

Each expected value is computed directly from the star schema with a filter context
that mirrors the Power BI test (year, category, store …), so the checklist cannot
drift from the data. Run after run_pipeline.py.

Usage:  python python/make_reconciliation_checklist.py
"""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "build" / "retail.duckdb"), read_only=True)


def v(sql: str) -> float:
    return float(con.execute(sql).fetchone()[0])


F = "FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key"
Y = lambda y: f"{F} WHERE d.year = {y}"
ns = lambda where: v(f"SELECT SUM(f.net_sales_usd) {where}")

ns25, ns24 = ns(Y(2025)), ns(Y(2024))
gp25 = v(f"SELECT SUM(f.gross_profit_usd) {Y(2025)}")
gp24 = v(f"SELECT SUM(f.gross_profit_usd) {Y(2024)}")
ord25 = v(f"SELECT COUNT(DISTINCT f.order_key) {Y(2025)}")
ord24 = v(f"SELECT COUNT(DISTINCT f.order_key) {Y(2024)}")
units25 = v(f"SELECT SUM(f.quantity) {Y(2025)}")
pvm = con.execute("SELECT price_effect, volume_effect, mix_effect, new_product_effect, lost_product_effect "
                  "FROM a06_price_volume_mix WHERE compare_year = 2025").fetchone()
cc = con.execute("SELECT constant_currency_growth, fx_impact_pts FROM a09_currency_adjusted "
                 "WHERE year = 2025 AND currency_code = 'ALL'").fetchone()
eur = con.execute("SELECT net_sales_local, constant_currency_growth FROM a09_currency_adjusted "
                  "WHERE year = 2025 AND currency_code = 'EUR'").fetchone()
dec25 = ns(f"{F} WHERE d.year_month = '2025-12'")
nov25 = ns(f"{F} WHERE d.year_month = '2025-11'")
ytd_jun25 = ns(f"{F} WHERE d.date BETWEEN DATE '2025-01-01' AND DATE '2025-06-30'")

rows = [
    # (id, measure, filter context, expected, kind)
    ("K01", "Net Sales", "No filters (all years)", v(f"SELECT SUM(net_sales_usd) FROM fact_sales"), "usd"),
    ("K02", "Gross Profit", "No filters (all years)", v(f"SELECT SUM(gross_profit_usd) FROM fact_sales"), "usd"),
    ("K03", "Orders", "No filters (all years)", v("SELECT COUNT(DISTINCT order_key) FROM fact_sales"), "int"),
    ("K04", "Units", "No filters (all years)", v("SELECT SUM(quantity) FROM fact_sales"), "int"),
    ("K05", "Order Lines", "No filters (all years)", v("SELECT COUNT(*) FROM fact_sales"), "int"),
    ("K06", "Net Sales", "dim_date[year] = 2025", ns25, "usd"),
    ("K07", "Gross Profit", "dim_date[year] = 2025", gp25, "usd"),
    ("K08", "Gross Margin %", "dim_date[year] = 2025", gp25 / ns25, "pct"),
    ("K09", "Orders", "dim_date[year] = 2025", ord25, "int"),
    ("K10", "AOV", "dim_date[year] = 2025", ns25 / ord25, "usd"),
    ("K11", "Units per Order", "dim_date[year] = 2025", units25 / ord25, "num"),
    ("K12", "Discount Rate", "dim_date[year] = 2025",
     v(f"SELECT SUM(f.discount_usd) / SUM(f.gross_sales_usd) {Y(2025)}"), "pct"),
    ("K13", "Net Sales PY", "dim_date[year] = 2025", ns24, "usd"),
    ("K14", "Net Sales YoY %", "dim_date[year] = 2025", ns25 / ns24 - 1, "pct"),
    ("K15", "Gross Profit YoY %", "dim_date[year] = 2025", gp25 / gp24 - 1, "pct"),
    ("K16", "Orders YoY %", "dim_date[year] = 2025", ord25 / ord24 - 1, "pct"),
    ("K17", "Net Sales", "year = 2025, dim_product[category] = Computers",
     ns(f"{F} JOIN dim_product p USING (product_key) WHERE d.year = 2025 AND p.category = 'Computers'"), "usd"),
    ("K18", "Net Sales", "year = 2025, dim_store[channel] = Online",
     ns(f"{F} JOIN dim_store s USING (store_key) WHERE d.year = 2025 AND s.channel = 'Online'"), "usd"),
    ("K19", "Gross Margin %", "year 2017–2025, fact_sales[discount_band] = 3. 10–15%",
     v(f"SELECT SUM(f.gross_profit_usd)/SUM(f.net_sales_usd) {F} WHERE d.year BETWEEN 2017 AND 2025 "
       "AND ROUND(f.discount_pct, 6) > 0.10"), "pct"),
    ("K20", "PVM Price Effect", "dim_date[year] = 2025", pvm[0], "usd"),
    ("K21", "PVM Volume Effect", "dim_date[year] = 2025", pvm[1], "usd"),
    ("K22", "PVM Mix Effect", "dim_date[year] = 2025", pvm[2], "usd"),
    ("K23", "PVM New Products", "dim_date[year] = 2025", pvm[3], "usd"),
    ("K24", "PVM Lost Products", "dim_date[year] = 2025", pvm[4], "usd"),
    ("K25", "PVM Check (should be 0)", "dim_date[year] = 2025", 0.0, "usd"),
    ("K26", "CC Growth %", "dim_date[year] = 2025", cc[0], "pct"),
    ("K27", "FX Impact pts", "dim_date[year] = 2025", cc[1], "pct"),
    ("K28", "Net Sales Local", "year = 2025, dim_currency[currency_code] = EUR", eur[0], "num"),
    ("K29", "CC Growth %", "year = 2025, dim_currency[currency_code] = EUR", eur[1], "pct"),
    ("K30", "Annualised Sales per m²", "year = 2025, dim_store[store_key] = 260 (Saarland)",
     v("SELECT annualised_sales_per_m2 FROM a08_store_productivity WHERE store_key = 260"), "usd"),
    ("K31", "Products in Class A", "dim_date[year] = 2025 (card visual, no product filter)",
     v("SELECT COUNT(*) FROM a07_product_pareto WHERE abc_class = 'A'"), "int"),
    ("K32", "Net Sales", "dim_date[year_month] = 2025-12", dec25, "usd"),
    ("K33", "Net Sales MoM %", "dim_date[year_month] = 2025-12", dec25 / nov25 - 1, "pct"),
    ("K34", "Net Sales YTD", "dim_date[date] = 2025-06-30 (or month = 2025-06)", ytd_jun25, "usd"),
    ("K35", "Net Sales R12M", "dim_date[year_month] = 2025-12", ns25, "usd"),
    ("K36", "Lines Below Cost", "No filters", v("SELECT COUNT(*) FROM fact_sales WHERE is_below_cost"), "int"),
]

Y25 = ["dim_date[year] = 2025"]
DAX_FILTERS = {
    **{k: [] for k in ("K01", "K02", "K03", "K04", "K05", "K36")},
    **{k: Y25 for k in ("K06", "K07", "K08", "K09", "K10", "K11", "K12", "K13", "K14", "K15", "K16",
                        "K20", "K21", "K22", "K23", "K24", "K25", "K26", "K27", "K31")},
    "K17": Y25 + ['dim_product[category] = "Computers"'],
    "K18": Y25 + ['dim_store[channel] = "Online"'],
    "K19": ["dim_date[year] IN {2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025}",
            'fact_sales[discount_band] = "3. 10–15%"'],
    "K28": Y25 + ['dim_currency[currency_code] = "EUR"'],
    "K29": Y25 + ['dim_currency[currency_code] = "EUR"'],
    "K30": Y25 + ["dim_store[store_key] = 260"],
    "K32": ['dim_date[year_month] = "2025-12"'],
    "K33": ['dim_date[year_month] = "2025-12"'],
    "K34": ['dim_date[year_month] = "2025-06"'],
    "K35": ['dim_date[year_month] = "2025-12"'],
}
TOL_NUM = {"usd": 0.01, "int": 0.0, "pct": 0.0001, "num": 0.01}

# --- machine-readable checks for powerbi/reconciliation/run_checks.ps1
import csv, json
rec_dir = ROOT / "powerbi" / "reconciliation"
rec_dir.mkdir(parents=True, exist_ok=True)
checks = []
for rid, measure, ctx, exp, kind in rows:
    filt = DAX_FILTERS[rid]
    args = "".join(", " + f for f in filt)
    checks.append({"id": rid, "measure": measure, "expected": float(exp), "tolerance": TOL_NUM[kind], "kind": kind,
                   "dax": f'EVALUATE ROW("v", CALCULATE([{measure}]{args}))'})
(rec_dir / "checks.json").write_text(json.dumps(checks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

results, meta = {}, {}
res_file = rec_dir / "results.csv"
if res_file.exists():
    with res_file.open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            results[r["id"]] = r
            meta = {"date": r.get("run_at", ""), "version": r.get("pbi_version", "")}

TOL = {"usd": "±0.01", "int": "exact", "pct": "±0.0001", "num": "±0.01"}
fmt = {"usd": lambda x: f"{x:,.2f}", "int": lambda x: f"{x:,.0f}", "pct": lambda x: f"{x:.6f}", "num": lambda x: f"{x:,.4f}"}

lines = [
    "# KPI reconciliation checklist: Power BI (DAX) vs. validated SQL",
    "",
    "_Generated by `python/make_reconciliation_checklist.py` from `build/retail.duckdb`. Do not edit the expected values by hand._",
    "",
    "**Purpose:** prove the native Power BI report computes the same numbers as the validated SQL model. "
    "**Don't describe the report as validated until every row passes.**",
    "",
    "## How to run",
    "1. Open `powerbi/RetailProfitability/RetailProfitability.pbip` in Power BI Desktop and refresh.",
    "2. Run `powershell -File powerbi/reconciliation/run_checks.ps1`. It connects to the model Power BI Desktop is "
    "hosting, runs each check below as a DAX query (`reconciliation/checks.json`) and writes "
    "`reconciliation/results.csv`.",
    "3. Run `python python/make_reconciliation_checklist.py` again to fill in the results columns.",
    "",
    "You can also check any row by hand: apply the filter context with slicers and read the measure from a card.",
    "",
    "Ratios are shown as decimals (0.559787 = 55.9787%).",
    "",
    "| ID | Measure | Filter context | Expected (SQL) | Tolerance | Power BI result | Pass? |",
    "|----|---------|----------------|---------------:|-----------|-----------------|-------|",
]
passed = failed = 0
for rid, measure, ctx, exp, kind in rows:
    got, ok = "", ""
    if rid in results and results[rid]["value"] not in ("", None):
        val = float(results[rid]["value"])
        good = abs(val - float(exp)) <= TOL_NUM[kind] + 1e-9
        got, ok = fmt[kind](val), ("✅ Pass" if good else "❌ Fail")
        passed += good
        failed += not good
    elif rid in results:
        got, ok = "(blank)", "❌ Fail"
        failed += 1
    lines.append(f"| {rid} | `{measure}` | {ctx} | {fmt[kind](exp)} | {TOL[kind]} | {got} | {ok} |")
lines += [
    "",
    "## Notes",
    "- **K19** needs the `discount_band` column from `power_query/fact_sales.m` and a year filter of 2017–2025.",
    "- **K20–K25 (PVM)** must be evaluated with exactly one full year selected. If K25 isn't 0, check that "
    "`dim_date` is marked as the date table.",
    "- **K31:** if two products tie exactly on gross profit at the 80% boundary, DAX (ties share a rank) and SQL "
    "(tie broken by product key) can differ by one. Document any difference; don't force it.",
    "- **K30** checks the store-productivity measure for a single store. Multi-store totals are space-weighted, "
    "not the median.",
    "",
    "## Sign-off",
    "",
    "| Date | Power BI Desktop version | Rows passed | Rows failed | Notes |",
    "|------|--------------------------|-------------|-------------|-------|",
    (f"| {meta['date']} | {meta['version']} | {passed} / {len(rows)} | {failed} | Run by run_checks.ps1 "
     "against the live model in Power BI Desktop |" if results else
     "|      |                          |  / " + str(len(rows)) + " |             |       |"),
]
out = ROOT / "powerbi" / "KPI_RECONCILIATION_CHECKLIST.md"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {out} ({len(rows)} checks)")
