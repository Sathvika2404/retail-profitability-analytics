# 7. Findings

**Every number here is historical and comes from the named output table.** The data is synthetic (SQLBI Contoso), so findings describe this dataset, not a real company. Interpretations are marked *Interpretation*.

## F1: Revenue fell for two years while margin stayed flat
*Source: a01_kpi_by_year*

| Year | Net sales | YoY | Gross margin | Orders | AOV |
|------|-----------|-----|--------------|--------|-----|
| 2023 | $43.83M | +78.9% | 55.9% | 19,145 | $2,289 |
| 2024 | $31.64M | −27.8% | 55.9% | 15,899 | $1,990 |
| 2025 | $29.28M | −7.5% | 56.0% | 15,709 | $1,864 |

- Gross margin stayed between **55.8% and 56.1% in every full year, 2017–2025**.
- The discount rate stayed between **5.8% and 6.1% of gross sales**.
- In 2025, orders fell only **1.2%** but AOV fell **6.3%**.
- AOV has fallen in six of the seven years since its 2018 high of $2,882. The exception was 2022, when it rose from $2,445 to $2,511.

*Interpretation:* the 2025 problem is order value and volume, not margin erosion or discount creep.

## F2: In 2025, product mix explains most of the decline; in 2024, volume did
*Source: a06_price_volume_mix*

| Bridge | Δ Net sales | Price | Volume | Mix | New | Lost |
|--------|-------------|-------|--------|-----|-----|------|
| 2023 → 2024 | −$12.19M | −$3.57M | −$7.41M | −$1.08M | +$0.08M | −$0.21M |
| 2024 → 2025 | −$2.36M | +$0.00M | −$0.50M | **−$1.88M** | +$0.27M | −$0.26M |

- In 2025, **mix accounts for 80%** of the decline: the sales mix shifted toward lower-priced products.
- Like-for-like prices were flat (+$1.6K).
- 2024's fall was mostly **fewer units** (−$7.41M), plus **lower like-for-like prices** (−$3.57M).

## F3: Deeper discounts go with lower margins, with no difference in units per line
*Source: a05_discount_depth, a05b_discount_depth_by_category (2017–2025)*

| Discount band | Share of net sales | Gross margin | Units per line |
|---------------|-------------------:|-------------:|---------------:|
| None | 41.2% | 58.4% | 3.14 |
| 0–5% | 7.9% | 57.2% | 3.13 |
| 5–10% | 21.9% | 54.7% | 3.15 |
| 10–15% | 28.9% | 52.9% | 3.14 |

- Within **every one of the 8 categories**, margin declines step by step as discount depth increases.
- Units per line show no consistent pattern: every category–band cell falls between 3.02 and 3.23.
- Discounts cost **$13.4M** of list-price revenue over 2017–2025.
- **Caveat:** discounts weren't randomly assigned, and this data can't show what would have sold without them. This finding is that there's **no evidence in this data that deeper discounts are associated with more units per line**. It isn't proof that discounts don't work.

## F4: Profit is concentrated in a quarter of the range
*Source: a07_product_pareto (2025)*

| Class | Products | Share of products | Share of gross profit |
|-------|---------:|------------------:|----------------------:|
| A | 638 | 26.1% | 80.0% |
| B | 631 | 25.8% | 15.0% |
| C | 1,179 | 48.2% | 5.0% |

## F5: Category performance diverged in 2025
*Source: a03_category_performance*

- **Computers** is the largest category: 35.6% of sales and 35.9% of gross profit. It fell **8.5%**.
- **TV and Video** fell **35.4%**, the largest decline.
- **Cameras and camcorders** grew **+29.7%**, Audio **+23.8%**, and Games and Toys **+18.8%**.
- Margins range from **52.3%** (Games and Toys) to **58.6%** (Music, Movies and Audio Books).

## F6: Online is the largest channel and the main source of the decline
*Source: a04_regional_performance (2025 vs 2024)*

- Online is **54.9%** of 2025 net sales, and it fell **18.0%**.
- US stores are 18.5% of sales and fell **9.9%**.
- Store sales grew in **all seven other countries**: Germany +49.6%, Italy +37.0%, Canada +24.0%, UK +21.9%, Netherlands +20.1%, France +18.3% and Australia +16.0%.
- Online delivery time improved from an average of **8.8 days (2016) to 3.0 days (2025)**, with a 90th percentile of 5 days (*a12_online_delivery*). Delivery times stayed near 3 days (2.84 in 2024, 2.97 in 2025), so there's no sign of a delivery-time collapse behind the online decline.

## F7: Store productivity varies 13×, and per-m² rankings penalise large stores
*Source: a08_store_productivity (57 physical stores open in 2025)*

- Annualised net sales per m²: **median $168**, interquartile range **$122–$210**, full range **$56–$741**.
- Most productive: Saarland, Germany, 350 m², $741/m².
- Least productive: North Dakota, US (3,500 m², $56/m²), Tasmania, Australia (2,000 m², $68/m²) and South Australia (3,000 m², $68/m²).
- Store size and sales per m² are negatively correlated (**r = −0.59**, Spearman −0.73, n = 57). **Much of this is mechanical:** size is the denominator of the ratio, while sales per day *rise* with size (r = +0.50). Large stores (≥ 2,000 m², n = 21) have a median of $125/m², against $189/m² for smaller stores (n = 36).
- *Interpretation:* a per-m² metric naturally favours small stores, so large-format stores should be benchmarked against each other.

## F8: Currency movement barely affected 2025
*Source: a09_currency_adjusted*

- **2025:** reported growth was −7.5% and constant-currency growth was −7.1%, so FX impact was **−0.3 points**.
- **2022:** reported growth was +49.7% and constant-currency growth was +56.7%, so the stronger dollar cost **7.0 points**.
- **2025 by currency:** EUR sales grew +13.5% in local currency; USD sales fell 21.5%.

## F9: Underperforming-product screen
*Source: a10_underperforming_products*

- **Priority tier: 153 products.** Each meets all three criteria: revenue down more than 20%, bottom-quartile margin in its subcategory, and Pareto class C. Together they had only **$189K of 2025 net sales (0.6%)**.
- **Watch tier: 622 products** meet two of the three criteria ($1.84M).

## F10: No below-cost sales
*Source: a11_margin_exceptions*

- **0 of 223,974 lines** were sold below cost.
- The lowest line margin is 40.6% and the median is 49.1%.
- There are no business exceptions to investigate in this dataset. The flag stays in the model for future data.
