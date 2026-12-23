# Report wireframes and visual configuration

> **As built (December 2026):** the generated report in `RetailProfitability/` implements pages 1–5, 7 (Product Detail drill-through) and 8 (QA). Page 6 (Store Detail) is left as a hand-build exercise. Differences from the sketches below: KPI cards use the visual title as the label; the discount chart shows units per **line** (not per order, because order-level comparisons are confounded by basket size); the Pareto chart shows the top 50 products with cumulative share computed across all products; and the scatter uses a `Store Size m²` measure on the X axis.

Canvas: 16:9 (1280 × 720). The page background is `#F5F7FA` from the theme. Every page has the same **header band** (title on the left; Year slicer and Channel slicer on the right) and a footer note: *"Source: SQLBI Contoso V2 (synthetic, MIT). Amounts in USD."*

## Page 1: Executive Overview
**Question:** how is the business doing, and is it a margin or a revenue problem?
```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Executive Overview                         [Year ▾ 2025]  [Channel ▾ All]    │
├────────────┬────────────┬────────────┬────────────┬────────────┬─────────────┤
│ Net Sales  │ Gross      │ Gross      │ Orders     │ AOV        │ CC Growth % │
│ $29.3M     │ Profit     │ Margin %   │ 15,709     │ $1,864     │ −7.1%       │
│ −7.5% vs PY│ $16.4M     │ 56.0%      │ −1.2%      │ −6.3%      │ FX −0.3 pts │
├────────────┴────────────┴────────────┼────────────┴────────────┴─────────────┤
│ Net Sales & Gross Margin % by month  │ Net Sales by Category (bar, sorted)   │
│ (line + column, Date hierarchy)      │ tooltip: GP, margin, YoY              │
├──────────────────────────────────────┼───────────────────────────────────────┤
│ Net Sales YoY % by Region (bar ±)    │ Smart narrative / 3 key findings text │
└──────────────────────────────────────┴───────────────────────────────────────┘
```
| Visual | Fields | Notes |
|--------|--------|-------|
| 6 KPI cards (new Card visual) | `[Net Sales]` + `[Net Sales YoY Label]` as reference label; `[Gross Profit]`; `[Gross Margin %]` + `[Gross Margin Change pts]`; `[Orders]` + `[Orders YoY %]`; `[AOV]`; `[CC Growth %]` + `[FX Impact pts]` | Conditional colour on YoY: theme good/bad |
| Line and clustered column | X: Date hierarchy (month); columns: `[Net Sales]`; line: `[Gross Margin %]` (secondary axis) | The flat margin line *is* the story |
| Bar | Y: `dim_product[category]`; X: `[Net Sales]` | Tooltip page: GP, margin, YoY |
| Bar | Y: region (`dim_store[country]`); X: `[Net Sales YoY %]` | Diverging colours via rules |

## Page 2: Profitability Drivers
**Question:** why did revenue change? Do discounts pay off?
```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Profitability Drivers                                   [Year ▾ 2025]        │
├──────────────────────────────────────────────────────────────────────────────┤
│ PVM waterfall: Net Sales PY → Price → Volume → Mix → New → Lost → Net Sales  │
├───────────────────────────────────────┬──────────────────────────────────────┤
│ Gross Margin % by discount band       │ Matrix: category × discount band     │
│ (column) + Units per Order (line)     │ values: Gross Margin %, heat colours │
├───────────────────────────────────────┴──────────────────────────────────────┤
│ Caption: "Association, not causation — discounts were not randomly assigned" │
└──────────────────────────────────────────────────────────────────────────────┘
```
- **Waterfall:** create a disconnected table `PVM Steps` (Enter data: Step, Sort = Price 1, Volume 2, Mix 3, New 4, Lost 5) and a measure:
  ```DAX
  PVM Value = SWITCH ( SELECTEDVALUE ( 'PVM Steps'[Step] ),
      "Price", [PVM Price Effect], "Volume", [PVM Volume Effect], "Mix", [PVM Mix Effect],
      "New", [PVM New Products], "Lost", [PVM Lost Products] )
  ```
  Waterfall category = `'PVM Steps'[Step]` (sort by Sort), Y = `[PVM Value]`. Show a card with `[PVM Check (should be 0)]` on the QA page.
- **Discount visuals:** use the year range 2017–2025 (a page-level filter on `dim_date[is_full_sales_year] = TRUE`) to match `a05`.

## Page 3: Products & Pareto
**Question:** where is profit concentrated, and what should be reviewed?
- Pareto: a line and clustered column chart. X = `dim_product[product_name]` sorted by `[Gross Profit]` descending; columns = `[Gross Profit]`; line = `[Cumulative GP %]`. Add a constant line at 80%.
- A card with `[Products in Class A]` and a text box: "x% of products = 80% of gross profit".
- A table of products with `[Net Sales]`, `[Gross Margin %]`, `[Net Sales YoY %]` and `[ABC Class]`, plus a slicer on ABC Class.
- **Drill-through** to *Product Detail*.

## Page 4: Stores & Regions
**Question:** which stores and countries perform, fairly measured?
- A filled map or bar of `[Net Sales]` by `dim_store[country]`.
- A scatter: X = `dim_store[square_meters]` (Don't summarize), Y = `[Annualised Sales per m²]`, Details = `dim_store[store_name]`, size = `[Net Sales]`. This shows the size effect (r ≈ −0.59; largely mechanical, since size is the ratio's denominator).
- A table: store, country, m², `[Net Sales]`, `[Annualised Sales per m²]`, `[Gross Margin %]`, `[Net Sales YoY %]`.
- Page filter: `dim_store[channel] = Physical store`. **Drill-through** to *Store Detail*.

## Page 5: Currency
**Question:** how much of growth is exchange rates?
- A clustered column by year: `[Net Sales YoY %]` vs. `[CC Growth %]`.
- A matrix: rows = `dim_currency[currency_code]`; values = `[Net Sales]`, `[Net Sales Local]`, `[Net Sales YoY %]`, `[CC Growth %]`, `[FX Impact pts]`.

## Page 6: Store Detail (drill-through, hidden from navigation)
Header: store name, country, m², status. Cards: Net Sales, GP, margin, sales per m². Monthly trend line. Top 10 products table.

## Page 7: Product Detail (drill-through)
Header: product, category, brand. Monthly units and net sales. Discount-band split. Sales by channel.

## Page 8: QA – Reconciliation (hidden)
A card or table for each row of `KPI_RECONCILIATION_CHECKLIST.md`.

## Usability checklist
- [ ] Every visual has a title phrased as a question or takeaway.
- [ ] Slicers are synced across pages (View ▸ Sync slicers).
- [ ] There's a "Reset filters" bookmark button on each page.
- [ ] Alt text is set on every visual (Format ▸ General ▸ Alt text).
- [ ] Tab order is set (View ▸ Selection ▸ Tab order).
- [ ] Colours are not the only way meaning is shown (labels and +/− signs too).
