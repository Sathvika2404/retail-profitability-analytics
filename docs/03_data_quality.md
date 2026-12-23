# 3. Data quality assessment

Every check below runs automatically in `sql/04_validation.sql` on each build. The results are written to `outputs/tables/validation_results.csv`.

## Summary

| Dimension | Check | Result |
|-----------|-------|--------|
| Uniqueness | (order_key, line_number) unique in fact; dimension keys unique | ✅ 0 duplicates |
| Completeness | Every line has an order header, and every header has at least one line | ✅ 0 orphans |
| Referential integrity | Fact → product, store, customer, date, currency | ✅ 0 orphans |
| Consistency | `sales.csv` agrees with `orders.csv` + `orderrows.csv` (quantity, prices, cost, date, customer, store, currency) | ✅ 0 mismatches |
| Validity | Quantity > 0; prices and costs > 0; net price ≤ list price | ✅ 0 violations |
| Validity | delivery_date ≥ order_date | ✅ 0 violations |
| Plausibility | Orders fall inside the store's open/close dates | ✅ 0 violations |
| Accuracy | Line exchange rate = USD→currency rate in the FX table on the order date | ✅ 0 mismatches |
| Business exception | Lines sold below cost | ✅ 0 lines (lowest line margin 40.6%) |
| **Data-quality issue** | Store with a close date but blank status | ⚠️ **1 store** (key 630, Utah, closed 2019-11-03). Status is inferred as *Closed* and flagged with `dq_status_inferred` |

## Other findings

1. **Price precision.** `NetPrice` has up to **6 decimal places** (for example 74.24325). Casting it to 4 decimals silently changed total net sales by about $0.53 and moved some lines across discount-band edges. The independent pandas test caught this, and staging now uses `DECIMAL(18,6)`. **Power BI note:** don't load price columns as *Fixed Decimal Number*, which only holds 4 decimal places. Use *Decimal Number*.
2. **Historical vs. current prices.** The product table holds *current* list price and cost. Order lines carry the price at the time of sale, which ranges from 0.6× to 2.5× of today's catalogue price; the average index falls from 1.14 in 2016 to 1.00 in 2024–2025. **All analysis uses line-level prices.** Using the product table's price for history would misstate revenue.
3. **Partial year.** Sales start on 2016-05-18, so 2016 is excluded from YoY headlines (`is_full_sales_year`).
4. **Online store.** It has no floor area (`square_meters` NULL) and is excluded from per-m² metrics.
5. **Same-day delivery.** 58% of lines (130,424) have zero delivery days; all of them are physical-store sales. Online delivery times are analysed separately (a12).
6. **Personal attributes.** The customer file includes names, street addresses and birthdays. They're synthetic, but they're excluded from staging anyway as a data-minimisation practice. A test asserts they're absent from the model.
7. **Synthetic data.** The data is internally consistent with no dirty records. That's why the data-quality work here focuses on *verifying* consistency and catching *modeling* errors (precision, historical prices), not on cleaning bad rows. The real, messy-data work is in Project 3 (UCI Online Retail II).

## What was not changed
No rows were deleted or imputed. The single data-quality fix (the inferred store status) is additive: the original value is kept in `status_raw`.
