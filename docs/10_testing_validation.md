# 10. Testing and validation

## Layers

| Layer | Tool | What it proves | Status |
|-------|------|----------------|--------|
| Source integrity | SHA-256 in `etl/download_data.py` | The input is the published release, unmodified | ✅ |
| Data quality | `sql/04_validation.sql` (28 checks) | Keys, integrity, consistency, validity, FX accuracy | ✅ 27 pass, 1 documented warning |
| Metric reconciliation | `sql/04_validation.sql` | Gross − discounts = net; net − COGS = GP; yearly and monthly totals = fact; PVM sums to Δ; Pareto ends at 100%; USD FX impact = 0 | ✅ |
| Independent recomputation | `tests/test_pipeline.py` (pytest, 9 tests) | Totals, yearly KPIs, AOV, YoY, discount bands, PVM 2025, Pareto A count and constant-currency growth all match a **pandas** computation from the **raw CSVs** | ✅ 9 / 9 |
| Privacy | pytest | No personal customer attributes in the model | ✅ |
| Native Power BI | `powerbi/KPI_RECONCILIATION_CHECKLIST.md` | DAX measures equal the SQL results under defined filters | ⏳ **Not yet run.** Needs the native report |

## Latest run

```
python python/run_pipeline.py  →  Validation: 27 passed, 1 warnings (documented), 0 errors
python -m pytest -q            →  9 passed
```

## A defect the tests caught
The first version of the staging SQL cast `NetPrice` to `DECIMAL(18,4)`. The source has up to 6 decimal places, so total net sales drifted by $0.53 and some lines crossed discount-band edges. `test_total_net_sales_and_profit_match_raw` and `test_discount_bands_match_raw` failed. The fix was `DECIMAL(18,6)`. This is why the KPIs are independently recomputed rather than only sanity-checked.

## How to rerun
```powershell
python python/run_pipeline.py
python -m pytest -q
```
The pipeline exits non-zero if any `error`-severity check fails.
