# 8. Recommendations

**These are proposals based on the historical findings, not measured outcomes.** No figure below is a forecast. Where an action's impact is uncertain, the recommendation is to **test** it.

| # | Recommendation | Evidence | How to validate | Owner |
|---|----------------|----------|-----------------|-------|
| R1 | **Diagnose the online decline first.** Online is 54.9% of sales and fell 18.0% in 2025, while seven of eight store countries grew. Break online down by customer country, category and new vs. returning customers. | F6 | Add a customer-level cut (Project 3 builds this cohort method) | E-commerce lead |
| R2 | **Address order value, not price.** Mix (−$1.88M) drove the 2025 decline, and like-for-like price was flat. Review assortment and merchandising of higher-priced categories (Computers −8.5%, TV & Video −35.4%) and attach-selling (AOV −6.3%). | F1, F2, F5 | Track AOV and the mix effect monthly in the Power BI PVM page | Merchandising |
| R3 | **Run a controlled test before keeping 10–15% discounts.** The deepest band carries a 5.5-point lower margin than undiscounted lines, with no difference in units per line. A randomized test (holdout stores or customers) is the only way to measure incremental volume. | F3 | A/B test design as in Project 5: pre-register the margin and volume metrics | Pricing |
| R4 | **Review the 153 Priority products for delisting or repricing.** They contribute 0.6% of 2025 sales, so revenue risk from removing them is small. Check strategic roles first (accessories, complements) before acting. | F9, F4 | Category-manager review using the a10 list | Merchandising |
| R5 | **Benchmark large-format stores separately.** Sales per m² is mechanically lower for large stores (r = −0.59 with size, while sales per day rise with size, r = +0.50), so a single league table is misleading. Compare ≥ 2,000 m² stores with each other and investigate the lowest (North Dakota, Tasmania, South Australia) for space use. | F7 | Add a store-size segment slicer; a12-style trend per store | Store operations |
| R6 | **Report constant-currency growth alongside USD growth.** FX was negligible in 2025 but cost 7.0 points in 2022. | F8 | Standing CC measure on the executive page | Finance |
| R7 | **Keep the below-cost flag and the data-quality checks in production.** They found no issues here, but they'll catch pricing errors in future loads. | F10, DQ | Scheduled refresh with the validation step | BI team |

## What this analysis cannot tell you
- Whether discounts *caused* any additional sales (that needs an experiment; see R3).
- Customer-level reasons for the online decline (this project doesn't analyse customers).
- Return rates or the cost of returns (not in the dataset).
- Anything about a real company (the data is synthetic).
