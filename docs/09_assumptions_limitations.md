# 9. Assumptions and limitations

## Assumptions
1. **Net sales is the revenue measure.** Taxes, shipping fees and returns aren't in the data.
2. **USD is the reporting currency.** Source prices are in USD; `ExchangeRate` converts them to the customer's currency on the order date (validated against the FX table).
3. **Online orders are attributed to the "Online" store,** not to the customer's country, in regional analysis.
4. **The store with a blank status but a close date is Closed** (1 store).
5. **Full years are 2017–2025.** 2016 starts on 18 May.
6. **Discount bands use the line's discount %.** The source discounts top out at 14%.
7. **Store productivity uses calendar days open in 2025.** It doesn't account for opening hours or temporary closures (not in the data).

## Limitations
- **Synthetic data.** The SQLBI generator produces realistic structure and distributions, but trends (the 2023 peak, stable margins, the price index) are generator parameters. The methods transfer to real data; the specific conclusions don't.
- **No returns.** Return rates can't be analysed, and returns aren't simulated. On real data, net sales would be reported net of returns.
- **Correlation only for discounts.** Discount assignment isn't random, so finding F3 is associative.
- **PVM depends on its definitions.** It's done at product level on net sales. Running it at subcategory level or on gross profit would give different splits. All the versions reconcile to the same total change.
- **Constant-currency method.** It uses the prior year's revenue-weighted average rate per currency. Other conventions (for example, budget rates) would give slightly different FX impacts.
- **Underperformer thresholds are judgement calls:** a 20% decline, the bottom margin quartile and Pareto class C. Changing them changes the list. The SQL makes them easy to adjust.
- **No customer analysis.** Retention, churn and lifetime value are covered in Project 3.
- **Native Power BI report not yet built.** The DAX in `powerbi/` is syntax-reviewed but **not yet executed in Power BI**. The KPI reconciliation checklist must be completed before any claim of native-report validation.
