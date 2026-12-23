# Power BI build guide: Retail Sales & Profitability

This kit gives you everything needed to build the **native** report yourself in Power BI Desktop (free). It does **not** contain a `.pbix` file. Nothing here has been executed in Power BI yet; run `KPI_RECONCILIATION_CHECKLIST.md` once you've built it.

**Estimated time:** 8–12 hours on the first build, about 3 hours on a rebuild.
**Prerequisites (from your Udemy course):** Power Query Editor, DAX, and Power BI Project 1 (data modeling).

| File | Use |
|------|-----|
| `power_query/*.m` | Power Query scripts for each table (paste into Advanced Editor) |
| `measures.dax` | All measures, grouped by display folder |
| `theme.json` | Report theme (navy palette) |
| `WIREFRAMES.md` | Page layouts and visual configuration |
| `KPI_RECONCILIATION_CHECKLIST.md` | 36 DAX-vs-SQL checks with expected values |
| `SERVICE_PUBLISHING.md` | Publishing to Power BI Service, plus refresh and RLS |

---

## Step 1: Get the data
1. Run the pipeline (`python python/run_pipeline.py`), or use the committed `data/processed/*.parquet` files.
2. Power BI Desktop ▸ **Transform data** ▸ **Manage Parameters** ▸ **New**: `DataFolder` (Text), set to your full `…\data\processed\` path **with a trailing backslash**.

## Step 2: Load the tables (Power Query)
For each of `fact_sales`, `dim_date`, `dim_product`, `dim_store`, `dim_customer` and `dim_currency`:
**Home ▸ New Source ▸ Blank Query ▸ Advanced Editor**, paste the matching `.m` file, and rename the query to the table name.

Check these in Power Query before you click **Close & Apply**:
- [ ] `fact_sales` has **223,974** rows (status bar ▸ "Column profiling based on entire data set").
- [ ] Money columns are **Decimal Number**, not Fixed Decimal. Fixed decimal holds only 4 decimal places, and the source prices have 6.
- [ ] `discount_band` exists with 4 values.

## Step 3: Model view
**Relationships**: all many-to-one (*), single cross-filter direction, all active:

| From | To |
|------|----|
| fact_sales[order_date_key] | dim_date[date_key] |
| fact_sales[product_key] | dim_product[product_key] |
| fact_sales[store_key] | dim_store[store_key] |
| fact_sales[customer_key] | dim_customer[customer_key] |
| fact_sales[currency_code] | dim_currency[currency_code] |

**Settings**
- [ ] `dim_date` ▸ **Mark as date table** using the `date` column. Time intelligence fails silently without this.
- [ ] Sort `dim_date[month_name]` by `month_number`, and `dim_date[year_month]` by `year_month_number`.
- [ ] Hide all key columns (`*_key`) and the raw amount columns in `fact_sales`, so report users use measures.
- [ ] Set summarisation to **Don't summarize** on `dim_date[year]`, `dim_store[square_meters]` and `dim_customer[age]`.
- [ ] Data categories: `dim_store[country]` = Country, `dim_store[state_region]` = State or Province, `dim_customer[city]` = City.
- [ ] Hierarchies: **Date** (year ▸ quarter ▸ month_name ▸ date) and **Product** (category ▸ subcategory ▸ product_name).

## Step 4: Measures
1. **Home ▸ Enter data**: create an empty table named `_Measures`, then load it.
2. Create each measure from `measures.dax` in `_Measures`, and set the **display folder** shown in the comments.
3. Formats:
   - Currency: `$#,0` (KPI cards `$#,0.0,,"M"`)
   - Percentages: `0.0%`
   - `AOV`: `$#,0.00`
4. Delete the placeholder column of `_Measures`. The table moves to the top of the field list.

**Understand the filter context before you copy.** For each measure, write one sentence in your own words explaining what CALCULATE or the iterator does. Those sentences are interview preparation (see `learning/03_interview_questions.md`).

## Step 5: Theme
**View ▸ Themes ▸ Browse for themes** ▸ `theme.json`.

## Step 6: Pages
Build the pages described in `WIREFRAMES.md`:
1. Executive Overview
2. Profitability Drivers (PVM and discounts)
3. Products & Pareto
4. Stores & Regions
5. Currency
6. *Store Detail* (drill-through)
7. *Product Detail* (drill-through)
8. *QA – Reconciliation* (hidden)

## Step 7: Drill-through
- **Store Detail:** add `dim_store[store_name]` to the page's **Drill-through** well, and keep "Keep all filters" on. A back button is added automatically.
- **Product Detail:** the same, with `dim_product[product_name]`.
- Test it: right-click a store on *Stores & Regions* ▸ Drill through ▸ Store Detail.

## Step 8: Row-level security (demonstration)
**Modeling ▸ Manage roles ▸ New role** `Country Manager`:
```DAX
[country] = "Germany"          // table: dim_store
```
To test, use **Modeling ▸ View as ▸ Country Manager**. Totals should show only German stores (2025 net sales 2,305,699.62). Online sales disappear because the online store's country is "Online". That's the expected behaviour; note it in your documentation. In the Service you'd use `USERPRINCIPALNAME()` with a mapping table; see `SERVICE_PUBLISHING.md`.

## Step 9: Reconcile
Complete **every row** of `KPI_RECONCILIATION_CHECKLIST.md` on the hidden QA page. Investigate any failure; don't adjust the expected values. Only once all rows pass may the README and portfolio say "Power BI report validated against SQL".

## Step 10: Screenshots for the portfolio
Export each page (**File ▸ Export ▸ Export to PDF**, or a screenshot at 1600 px wide) to `powerbi/screenshots/`:
`01_executive.png`, `02_drivers.png`, `03_products.png`, `04_stores.png`, `05_currency.png`, `qa_reconciliation.png`.
These replace the web previews on the portfolio site.

## Common problems

| Symptom | Likely cause |
|---------|-------------|
| YoY or PY measures are blank | `dim_date` not marked as date table, or the relationship uses the wrong column |
| Totals differ by a few cents from SQL | Columns loaded as Fixed Decimal (4 dp) |
| PVM Check ≠ 0 | More than one year selected, or no year selected |
| Margin by discount band looks wrong | `discount_band` built without rounding `discount_pct` to 6 dp |
| Slow ABC Class measure | Expected: it's O(n²) over 2.5K products. Use it on a filtered table, not on a 224K-row visual |
