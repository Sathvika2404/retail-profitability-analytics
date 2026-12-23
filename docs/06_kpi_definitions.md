# 6. KPI definitions and calculation logic

Each KPI has one definition, used identically in SQL (`sql/03_analysis`) and DAX (`powerbi/measures.dax`).

| KPI | Definition | SQL | DAX measure |
|-----|-----------|-----|-------------|
| Gross sales | Σ quantity × list price | `SUM(gross_sales_usd)` | `[Gross Sales]` |
| Discounts | Σ quantity × (list − net price) | `SUM(discount_usd)` | `[Discount Amount]` |
| **Net sales (Revenue)** | Σ quantity × net price | `SUM(net_sales_usd)` | `[Net Sales]` |
| COGS | Σ quantity × unit cost | `SUM(cogs_usd)` | `[COGS]` |
| Gross profit | Net sales − COGS | `SUM(gross_profit_usd)` | `[Gross Profit]` |
| Gross margin % | Gross profit ÷ net sales | ratio of sums | `[Gross Margin %]` |
| Discount rate | Discounts ÷ gross sales | ratio of sums | `[Discount Rate]` |
| Orders | Distinct order keys | `COUNT(DISTINCT order_key)` | `[Orders]` |
| Units | Σ quantity | `SUM(quantity)` | `[Units]` |
| Average order value (AOV) | Net sales ÷ orders | a01: mean of order totals (identical) | `[AOV]` |
| Units per order | Units ÷ orders | | `[Units per Order]` |
| YoY growth % | (This period ÷ same period last year) − 1 | `LAG` over years / months | `[Net Sales YoY %]` |
| MoM growth % | (This month ÷ previous month) − 1 | `LAG(…,1)` on the month grid | `[Net Sales MoM %]` |
| Discount band | 0%; (0,5%]; (5,10%]; (10,15%] on discount_pct | `CASE` | Power Query column |
| PVM effects | See below | a06 | `[PVM …]` measures |
| Annualised sales per m² | Net sales × 365 ÷ (m² × days open in period) | a08 | `[Annualised Sales per m²]` |
| Constant-currency sales | Σ_currency local sales ÷ prior-year average rate | a09 | `[CC Net Sales]` |
| FX impact (pts) | Reported growth − constant-currency growth | a09 | `[FX Impact pts]` |
| ABC class | A = first 80% of cumulative gross profit; B = next 15%; C = last 5% | a07 | `[Cumulative GP %]` + rule |

## Rules that prevent common errors
- **Ratios are ratios of sums, never averages of ratios.** For example, gross margin % = Σ gross profit ÷ Σ net sales, not the average of line margins.
- **Partial periods.** YoY headline figures use full years only (2017–2025).
- **Historical prices.** Always the line's `unit_price_usd` / `net_price_usd`, never `dim_product.current_list_price_usd`.
- **AOV.** Distinct orders, not lines. One order averages 2.4 lines.

## Price–volume–mix (a06)
For continuing products (sold in both years), with p = net sales ÷ units per product and P̄₀ = prior-year average price of continuing products:

| Effect | Formula | Meaning |
|--------|---------|---------|
| Price | Σ q₁ · (p₁ − p₀) | Like-for-like price change |
| Volume | (Q₁ − Q₀) · P̄₀ | More or fewer units at last year's average price |
| Mix | Σ q₁ · p₀ − Q₁ · P̄₀ | Shift toward higher- or lower-priced products |
| New | Σ net sales of products not sold last year | |
| Lost | −Σ last-year net sales of products not sold this year | |

The five effects sum **exactly** to the change in net sales. This is validated for every year pair.

## Store productivity (a08)
Annualised sales per m² = net sales × 365 ÷ (m² × days open in the year). It's computed per store; the summary statistics are the distribution across stores. A store open for part of the year isn't penalised.

## Constant currency (a09)
CC sales(y) = Σ_c local sales(y, c) ÷ avg rate(y−1, c), where the average rate is revenue-weighted: local sales ÷ USD sales. FX impact = reported USD growth − CC growth. By construction, the USD currency has zero FX impact (validated).
