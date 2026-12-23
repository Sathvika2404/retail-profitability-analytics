# Retail Sales & Profitability Analytics

**SQL · DuckDB · Python · Power BI (DAX, Power Query) · Dimensional modeling**

An end-to-end analysis of ten years of multi-currency retail sales: a validated star schema, 13 analytical SQL queries, an automated test suite that re-derives the headline numbers independently, and a **native Power BI report** (7 pages, 54 DAX measures) that reconciles to the SQL on all 36 KPI checks.

> **Status:** analysis, validation and the native Power BI report are complete. The report was opened, refreshed and tested in Power BI Desktop 2.161; its DAX measures match the validated SQL on **36 / 36** reconciliation checks. See [Project status](#project-status).

---

## Executive summary

Contoso, a fictional consumer-electronics retailer, has operated 73 physical stores in 8 countries over the period (57 open in 2025) plus an online store, selling in 5 currencies. Net sales peaked at **$43.8M in 2023**, then fell **27.8% in 2024** and another **7.5% in 2025, to $29.3M**. Gross margin stayed between **55.8% and 56.1% in every year**, so the decline is a revenue problem, not a margin problem.

What the analysis shows (2025 vs. 2024 unless stated):

1. **Product mix drove most of the 2025 decline.** A price–volume–mix bridge attributes **−$1.88M of the −$2.36M change to mix**: the sales mix shifted toward lower-priced products. Volume contributed −$0.50M and like-for-like price was flat. Average order value fell 6.3%, to $1,864, while order count fell only 1.2%.
2. **Deeper discounts go with lower margins, with no difference in units per line.** Across 2017–2025, lines discounted 10–15% earned a 52.9% gross margin, against 58.4% for undiscounted lines. Units per line were essentially identical (3.13–3.15) in every discount band. This is an association in historical data, not proof of what discounts cause.
3. **Profit is concentrated.** 26% of products sold in 2025 (638 of 2,448) produced 80% of gross profit. 48% of products produced only 5%.
4. **Online is the largest and weakest channel.** Online is 54.9% of 2025 sales but fell 18.0%. US stores fell 9.9%. Every other country's stores grew, with Germany up 49.6%.
5. **Store productivity varies widely.** Annualised net sales per m² ranged from $56 to $741 across 57 stores, with a median of $168. The three least productive stores are all large-format (2,000–3,500 m²).
6. **Currency movement barely affected 2025.** Constant-currency growth was −7.1% vs. −7.5% reported. In 2022 a stronger dollar cut reported growth by 7.0 points.

Recommendations are in [docs/08_recommendations.md](docs/08_recommendations.md). They're labeled as proposals to test, not as proven outcomes.

## Dashboard (native Power BI)

Screenshots from the Power BI Project in [`powerbi/RetailProfitability/`](powerbi/RetailProfitability/), taken in Power BI Desktop with the Year slicer on 2025.

![Executive Overview: KPI cards, monthly net sales with a flat margin line, category and country views](powerbi/screenshots/01_executive_overview.jpg)

| | |
|---|---|
| ![Profitability Drivers: price-volume-mix waterfall and discount-band margins](powerbi/screenshots/02_profitability_drivers.jpg) | ![Products & Pareto: top-50 products and cumulative profit share](powerbi/screenshots/03_products_pareto.jpg) |
| ![Stores & Regions: country sales and the store size vs sales per m² scatter](powerbi/screenshots/04_stores_regions.jpg) | ![Currency: reported vs constant-currency growth](powerbi/screenshots/05_currency.jpg) |

Pages: Executive Overview · Profitability Drivers (PVM waterfall) · Products & Pareto (ABC classes) · Stores & Regions · Currency · Product Detail (drill-through) · QA – Reconciliation (hidden). Open `RetailProfitability.pbip` in Power BI Desktop and click **Refresh**; the `DataFolder` parameter must point at your copy of `data/processed/`.

## Business problem

Leadership sees revenue falling for two years and wants to know **why** and **where to act**. Is it pricing, fewer customers, a worse product mix, discounting, specific stores or regions, or currency? Each recommendation must be backed by a reproducible number. Full requirements and stakeholders: [docs/01_business_problem.md](docs/01_business_problem.md).

## Data

| | |
|---|---|
| Source | [SQLBI Contoso Data Generator V2](https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data), ready-to-use CSV, 100K-order tier |
| License | MIT © 2024 SQLBI ([DATA_LICENSE.md](DATA_LICENSE.md)) |
| Nature | **Synthetic.** The generator produces realistic structure, but trends such as the 2023 peak are generator settings, not real market events. This project demonstrates method; it does not make claims about a real company. |
| Size | 223,974 order lines · 93,470 orders · 52,189 customers with orders · 2,517 products · 74 stores (incl. online) · 5 currencies |
| Period | 2016-05-18 → 2025-12-31 (2016 is partial and excluded from year-over-year headlines) |
| Not available | Returns. They're excluded from this analysis rather than simulated. |

Raw files aren't committed because of their size. `etl/download_data.py` fetches them and verifies a pinned SHA-256. The cleaned star schema is committed as Parquet in `data/processed/`.

## Architecture

```mermaid
flowchart LR
  A[GitHub release<br/>csv-100k.7z] -->|download + SHA-256| B[data/raw/*.csv]
  B -->|01_staging.sql| C[stg_* typed tables]
  C -->|02_model.sql| D[(Star schema<br/>fact_sales + 5 dims)]
  D -->|03_analysis/*.sql| E[13 analysis tables]
  D & E -->|04_validation.sql| F{28 checks}
  F -->|pass| G[data/processed/*.parquet]
  F -->|pass| H[outputs/tables + results.json]
  G --> I["Power BI report<br/>(powerbi/RetailProfitability)"]
  H --> J[charts · docs · website]
  B -.->|independent pandas recompute| K[pytest suite]
  H -.-> K
```

**Star schema:** `fact_sales` (grain: one order line) → `dim_date`, `dim_product`, `dim_store`, `dim_customer`, `dim_currency`. All relationships are many-to-one and single-direction. Details: [docs/05_data_model.md](docs/05_data_model.md).

## Repository guide

| Path | Contents |
|------|----------|
| `etl/download_data.py` | Checksum-verified download of the source data |
| `sql/01_staging.sql` | Typed staging tables, with personal attributes dropped |
| `sql/02_model.sql` | Star schema |
| `sql/03_analysis/` | `a01`–`a12`: one file per business question |
| `sql/04_validation.sql` | 28 data-quality and reconciliation checks |
| `python/run_pipeline.py` | Runs everything and exports Parquet, CSV and `results.json` |
| `python/make_charts.py` | SVG/PNG charts from the outputs |
| `tests/test_pipeline.py` | pytest: the SQL checks plus independent pandas recomputation from raw files |
| `powerbi/` | Native Power BI Project (`RetailProfitability/`, TMDL model + PBIR report), the generator that builds it from the M queries and DAX library (`build_pbip.py`), theme, wireframes, KPI reconciliation (checks, runner, results), Service publishing guide |
| `docs/` | Requirements, data dictionary, data quality, transformations, model, KPIs, findings, recommendations, limitations, testing |
| `learning/` | Walkthrough, decisions, interview Q&A, exercises, skills checklist, pitches, resume bullets |
| `outputs/` | Generated tables, charts and `results.json` (committed so results are reviewable without running anything) |

## Reproduce

Requires Python 3.12 or 3.13.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python etl/download_data.py      # ~10 MB, verified by SHA-256
python python/run_pipeline.py    # builds build/retail.duckdb, runs 28 checks
python python/make_charts.py
python -m pytest -q              # 9 tests
```

## Validation

- **28 SQL checks** (`sql/04_validation.sql`): 27 pass and 1 documented data-quality warning. That warning is one store with a close date but a blank status, which is inferred as Closed.
  - Checks cover keys, referential integrity, header/line consistency, exchange rates against the FX table, store open dates, and totals that reconcile to the cent.
  - The price–volume–mix effects sum exactly to the change in net sales.
- **9 pytest tests:** headline KPIs are recomputed **in pandas directly from the raw CSVs** and must match SQL to the cent. This caught a real bug during development: the source prices carry 6 decimal places, and an early 4-decimal staging type silently dropped $0.53 and shifted discount-band boundaries.
- Details: [docs/10_testing_validation.md](docs/10_testing_validation.md).

## Project status

| Stage | Status |
|-------|--------|
| AI-assisted development (SQL, Python, docs) | ✅ Complete |
| Technical validation (SQL checks + independent pandas tests) | ✅ Complete: 28 checks, 9 tests |
| Native Power BI report | ✅ Complete: 7 pages, opened and refreshed in Power BI Desktop 2.161 |
| Power BI KPI reconciliation (DAX vs. SQL) | ✅ 36 / 36 checks pass ([checklist](powerbi/KPI_RECONCILIATION_CHECKLIST.md)) |
| Independently demonstrated skills | ⏳ See [AUTHORSHIP.md](AUTHORSHIP.md) |
| Approved for public publication | ⏳ Pending owner review |

## Authorship

This project was developed with AI assistance. [AUTHORSHIP.md](AUTHORSHIP.md) records which parts were AI-assisted and which have been independently rebuilt and verified by the author.

## License

Code: MIT ([LICENSE](LICENSE)). Data: MIT © SQLBI ([DATA_LICENSE.md](DATA_LICENSE.md)).
