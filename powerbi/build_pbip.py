"""Generate the native Power BI Project for the retail profitability report.

    python powerbi/build_pbip.py            # writes powerbi/RetailProfitability/

Sources of truth (edit these, then regenerate):
  * powerbi/power_query/*.m   Power Query (M) for each table
  * powerbi/measures.dax      DAX measure library
  * powerbi/theme.json        report theme
Open powerbi/RetailProfitability/RetailProfitability.pbip in Power BI Desktop,
then Home > Refresh. The DataFolder parameter points at this repo's data/processed/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from pbip_lib import (C, M, Column, Measure, Model, Page, Report, Table, color, in_filter, lit,  # noqa: E402
                      page_filter, parse_dax_library, textbox, uid, visual, write_project)

NAME = "RetailProfitability"
OUT = HERE / NAME
DATA = REPO / "data" / "processed"
MS = "_Measures"

NAVY, INK, ACCENT, GOLD, MUTED, GOOD, BAD = "#0B1F3A", "#0B1F3A", "#1F4E9A", "#B08D57", "#5B6B82", "#1F7A4D", "#B4532A"

# ----------------------------------------------------------------------------- model
FACT_SUM = {"quantity", "unit_price_usd", "gross_sales_usd", "discount_usd", "net_sales_usd", "cogs_usd",
            "gross_profit_usd", "net_sales_local"}
MONEY = {"unit_price_usd", "net_price_usd", "unit_cost_usd", "gross_sales_usd", "discount_usd", "net_sales_usd",
         "cogs_usd", "gross_profit_usd", "net_sales_local", "current_list_price_usd", "current_cost_usd"}
HIDDEN = {"fact_sales": {"order_date_key", "customer_key", "store_key", "product_key", "currency_code",
                         "order_key", "line_number"},
          "dim_date": {"date_key"}, "dim_product": {"product_key", "category_key", "subcategory_key"},
          "dim_store": {"store_key"}, "dim_customer": {"customer_key"}}
SORT_BY = {("dim_date", "month_name"): "month_number", ("dim_date", "month_short"): "month_number",
           ("dim_date", "year_month"): "year_month_number", ("dim_date", "day_of_week"): "day_of_week_number"}
EXTRA_COLS = {"fact_sales": [("discount_band", "string")]}

FORMATS = {
    "%": "0.0%", "pts": "+0.0%;-0.0%;0.0%", "money": r"\$#,0;(\$#,0);\$#,0", "money2": r"\$#,0.00;(\$#,0.00);\$#,0.00",
    "int": "#,0", "dec2": "#,0.00",
}


def measure_format(name: str) -> str | None:
    if name.endswith(("Label",)) or name in ("ABC Class",):
        return None
    if name in ("Gross Margin Change pts", "FX Impact pts"):
        return FORMATS["pts"]
    if name.endswith("%") or name in ("Discount Rate", "Class A Share of Products"):
        return FORMATS["%"]
    if name in ("Orders", "Orders PY", "Order Lines", "Units", "Units PY", "Lines Below Cost", "GP Rank",
                "Products in Class A", "Products Sold", "Store Days Open in Period", "Store Size m²"):
        return FORMATS["int"]
    if name in ("Units per Order", "Units per Line"):
        return FORMATS["dec2"]
    if name in ("AOV", "AOV PY", "Annualised Sales per m²"):
        return FORMATS["money2"]
    if name == "PVM Check (should be 0)":
        return FORMATS["money2"]
    return FORMATS["money"]


def arrow_type(t) -> str:
    s = str(t)
    if s.startswith(("int", "uint")):
        return "int64"
    if s.startswith(("decimal", "double", "float")):
        return "double"
    if s.startswith("date"):
        return "dateTime"
    if s == "bool":
        return "boolean"
    return "string"


def build_model() -> Model:
    model = Model(NAME)
    model.expressions.append((
        "DataFolder",
        f'"{DATA}\\" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        "Folder holding the processed Parquet files (ends with a backslash)."))
    for tname in ["fact_sales", "dim_date", "dim_product", "dim_store", "dim_customer", "dim_currency"]:
        schema = pq.read_schema(DATA / f"{tname}.parquet")
        cols = []
        for n, t in zip(schema.names, schema.types):
            dt = arrow_type(t)
            fmt = None
            if n in MONEY:
                fmt = FORMATS["money2"]
            elif dt == "dateTime":
                fmt = "yyyy-mm-dd"
            elif n == "discount_pct":
                fmt = "0.0%"
            summarize = "sum" if (tname == "fact_sales" and n in FACT_SUM) else "none"
            cols.append(Column(n, dt, hidden=n in HIDDEN.get(tname, set()), summarize=summarize, fmt=fmt,
                               sort_by=SORT_BY.get((tname, n)), key=(tname == "dim_date" and n == "date")))
        for n, dt in EXTRA_COLS.get(tname, []):
            cols.append(Column(n, dt))
        m = (HERE / "power_query" / f"{tname}.m").read_text(encoding="utf-8")
        model.tables.append(Table(tname, cols, m, date_table=(tname == "dim_date")))

    model.tables.append(Table(
        "PVM Steps",
        [Column("Step", "string", sort_by="Sort"), Column("Sort", "int64", hidden=True)],
        'let\n    Source = #table(type table [Step = text, Sort = Int64.Type],\n'
        '        {{"Price", 1}, {"Volume", 2}, {"Mix", 3}, {"New products", 4}, {"Lost products", 5}})\n'
        'in\n    Source',
        description="Disconnected table that orders the price-volume-mix waterfall."))

    measures = [Measure(m["name"], m["expr"], fmt=measure_format(m["name"]), folder=m["folder"])
                for m in parse_dax_library(HERE / "measures.dax")]
    model.tables.append(Table(
        MS, [Column("Placeholder", "string", hidden=True)],
        'let\n    Source = #table(type table [Placeholder = text], {})\nin\n    Source',
        measures=measures, description="Home table for every report measure (see powerbi/measures.dax)."))

    model.relationships += [
        ("fact_sales", "order_date_key", "dim_date", "date_key"),
        ("fact_sales", "product_key", "dim_product", "product_key"),
        ("fact_sales", "store_key", "dim_store", "store_key"),
        ("fact_sales", "customer_key", "dim_customer", "customer_key"),
        ("fact_sales", "currency_code", "dim_currency", "currency_code"),
    ]
    return model


# ----------------------------------------------------------------------------- report helpers
W, H, PAD, GAP = 1280, 720, 24, 12
H1 = {"fontWeight": "bold", "fontSize": "20pt", "color": NAVY, "fontFamily": "Segoe UI Semibold"}
SUB = {"fontSize": "11pt", "color": MUTED}
BODY = {"fontSize": "10.5pt", "color": INK}
BOLD = {"fontSize": "10.5pt", "color": INK, "fontWeight": "bold"}
NOTE = {"fontSize": "8.5pt", "color": MUTED, "fontStyle": "italic"}
FOOTER = "Source: SQLBI Contoso V2 (synthetic data, MIT licence). Amounts in USD unless stated. Built by Sathvika Bolishetty."


def header(page: Page, title: str, question: str, slicers=("year", "channel")):
    page.add(textbox(PAD, 10, 760, 64, [[(title, H1)], [(question, SUB)]], z=1))
    x = W - PAD
    out = {}
    for s in reversed(slicers):
        x -= 190
        if s == "year":
            out["year"] = page.add(slicer(x, 14, 180, 60, C("dim_date", "year"), "Year", [2025], z=2))
        elif s == "channel":
            out["channel"] = page.add(slicer(x, 14, 180, 60, C("dim_store", "channel"), "Channel", None, z=3))
        x -= GAP
    page.add(textbox(PAD, H - 26, W - 2 * PAD, 22, [[(FOOTER, NOTE)]], z=99))
    return out


def slicer(x, y, w, h, field, label, selected, z=0):
    objects = {"data": [{"properties": {"mode": lit("Dropdown")}}],
               "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(MUTED)}}]}
    if selected:
        objects["general"] = [{"properties": {"filter": {"filter": in_filter(field[1], field[2], selected)}}}]
    return visual("slicer", x, y, w, h, roles={"Values": [field]}, objects=objects, z=z,
                  sync_group=label, alt=f"{label} filter",
                  container={"border": [{"properties": {"show": lit(False)}}],
                             "background": [{"properties": {"show": lit(False)}}]})


UNITS = {"Net Sales": 1e6, "Gross Profit": 1e6, "Net Sales PY": 1e6, "Net Sales YoY": 1e6}


def card(x, y, w, h, measure, label, *, z=0, size=21):
    """KPI card: the visual title carries the label, the value is formatted per measure."""
    props = {"color": color(NAVY), "fontSize": lit(float(size))}
    if measure in UNITS:
        props["labelDisplayUnits"] = {"expr": {"Literal": {"Value": f"{int(UNITS[measure])}D"}}}
        props["labelPrecision"] = {"expr": {"Literal": {"Value": "2L"}}}
    elif measure in ("Orders", "Units", "Products in Class A", "Products Sold", "AOV"):
        props["labelDisplayUnits"] = {"expr": {"Literal": {"Value": "1D"}}}
        props["labelPrecision"] = {"expr": {"Literal": {"Value": "0L"}}}
    objects = {"labels": [{"properties": props}],
               "categoryLabels": [{"properties": {"show": lit(False)}}]}
    return visual("card", x, y, w, h, roles={"Values": [M(MS, measure)]}, objects=objects, z=z,
                  title=label, alt=f"{label} KPI card")


def kpi_row(page: Page, y: int, tiles):
    n = len(tiles)
    w = (W - 2 * PAD - (n - 1) * GAP) // n
    for i, (measure, label) in enumerate(tiles):
        page.add(card(PAD + i * (w + GAP), y, w, 100, measure, label, z=10 + i))


def secondary_from_zero():
    """Start the secondary (line) axis at 0 so small changes are not exaggerated."""
    return {"valueAxis": [{"properties": {"secStart": {"expr": {"Literal": {"Value": "0D"}}}}}]}


def data_labels(show=True):
    return {"labels": [{"properties": {"show": lit(show)}}]}


# ----------------------------------------------------------------------------- pages
def build_report() -> Report:
    rep = Report(NAME, HERE / "theme.json", HERE / "_pbip_assets" / "Fluent2-CY26SU12.json")

    # 1 ---------------------------------------------------------------- Executive overview
    p = Page("Executive Overview")
    header(p, "Executive Overview", "Is 2025's decline a margin problem or a revenue problem?")
    kpi_row(p, 84, [("Net Sales", "Net sales"), ("Net Sales YoY %", "vs prior yr"),
                    ("Gross Profit", "Gross profit"), ("Gross Margin %", "Gross margin"), ("Orders", "Orders"),
                    ("AOV", "Avg order"), ("CC Growth %", "Const. currency")])
    p.add(visual("lineClusteredColumnComboChart", PAD, 196, 610, 250, z=40,
                 roles={"Category": [C("dim_date", "year_month")], "Y": [M(MS, "Net Sales")],
                        "Y2": [M(MS, "Gross Margin %")]},
                 objects=secondary_from_zero(),
                 title="Net sales moved; gross margin stayed flat (margin axis starts at 0%)",
                 alt="Monthly net sales columns with gross margin percentage line"))
    p.add(visual("clusteredBarChart", 646, 196, 610, 250, z=41,
                 roles={"Category": [C("dim_product", "category")], "Y": [M(MS, "Net Sales")]},
                 sort=(M(MS, "Net Sales"), "Descending"), objects=data_labels(),
                 title="Net sales by category", alt="Net sales by product category, largest first"))
    p.add(visual("clusteredBarChart", PAD, 458, 610, 230, z=42,
                 roles={"Category": [C("dim_store", "country")], "Y": [M(MS, "Net Sales YoY %")]},
                 sort=(M(MS, "Net Sales YoY %"), "Descending"), objects=data_labels(),
                 title="Net sales growth vs prior year, by store country",
                 alt="Year-over-year net sales growth by store country"))
    p.add(textbox(646, 458, 610, 230, [
        [("Key findings, FY2025 (validated against SQL)", BOLD)],
        [("1. Net sales fell 7.5% to $29.3M while gross margin held at 56.0%: a revenue problem, not a margin problem.", BODY)],
        [("2. Product mix drove $1.88M of the $2.36M decline; like-for-like prices were flat (+$1.6K).", BODY)],
        [("3. Online (54.9% of sales) fell 18.0% and US stores fell 9.9%, while stores in all seven other countries grew.", BODY)],
        [("4. Constant-currency growth was −7.1%: exchange rates explain only 0.3 points of the decline.", BODY)],
        [("Use the slicers to explore other years; these four statements describe 2025.", NOTE)],
    ], z=43, bg="#FFFFFF"))
    rep.pages.append(p)

    # 2 ---------------------------------------------------------------- Profitability drivers
    p = Page("Profitability Drivers")
    s = header(p, "Profitability Drivers", "Why did net sales change, and do deeper discounts pay off?", ("year",))
    wf = p.add(visual("waterfallChart", PAD, 84, 820, 300, z=40,
                      roles={"Category": [C("PVM Steps", "Step")], "Y": [M(MS, "PVM Value")]},
                      sort=(C("PVM Steps", "Step"), "Ascending"), objects=data_labels(),
                      title="Net sales change vs prior year: price, volume, mix, new and lost products",
                      alt="Waterfall chart decomposing the year-over-year net sales change"))
    for i, (m, lab) in enumerate([("Net Sales PY", "Prior year"), ("Net Sales", "Selected year"),
                                  ("Net Sales YoY", "Change")]):
        p.add(card(856, 84 + i * 102, 400, 92, m, lab, z=50 + i))
    disc_filter = [page_filter("dim_date", "is_full_sales_year", [True])]
    d1 = p.add(visual("lineClusteredColumnComboChart", PAD, 396, 610, 262, z=60,
                      roles={"Category": [C("fact_sales", "discount_band")], "Y": [M(MS, "Gross Margin %")],
                             "Y2": [M(MS, "Units per Line")]},
                      sort=(C("fact_sales", "discount_band"), "Ascending"),
                      objects=data_labels() | secondary_from_zero(),
                      title="Deeper discounts: lower margin, same units per line (2017–2025)",
                      alt="Gross margin and units per line by discount band, 2017 to 2025",
                      filters=disc_filter))
    d2 = p.add(visual("pivotTable", 646, 396, 610, 262, z=61,
                      roles={"Rows": [C("dim_product", "category")], "Columns": [C("fact_sales", "discount_band")],
                             "Values": [M(MS, "Gross Margin %")]},
                      title="Gross margin % by category and discount band (2017–2025)",
                      alt="Matrix of gross margin by category and discount band", filters=disc_filter))
    p.add(textbox(PAD, 660, W - 2 * PAD, 28, [[(
        "Association, not causation: discounts were not randomly assigned, so these visuals can't show what would "
        "have sold without them. The discount visuals ignore the Year slicer and cover 2017–2025.", NOTE)]], z=70))
    p.interactions = [(s["year"]["name"], d1["name"]), (s["year"]["name"], d2["name"])]
    rep.pages.append(p)

    # 3 ---------------------------------------------------------------- Products & Pareto
    p = Page("Products & Pareto")
    header(p, "Products & Pareto", "Where is gross profit concentrated, and which products need review?")
    top50 = [{"name": uid("top50"), "field": {"Column": {"Expression": {"SourceRef": {"Entity": "dim_product"}},
                                                          "Property": "product_name"}},
              "type": "TopN",
              "filter": {"Version": 2, "From": [
                  {"Name": "subquery", "Expression": {"Subquery": {"Query": {
                      "Version": 2,
                      "From": [{"Name": "d", "Entity": "dim_product", "Type": 0},
                               {"Name": "m", "Entity": MS, "Type": 0}],
                      "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}},
                                             "Property": "product_name"}, "Name": "field"}],
                      "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                          "Expression": {"SourceRef": {"Source": "m"}}, "Property": "Gross Profit"}}}],
                      "Top": 50}}}, "Type": 2},
                  {"Name": "d", "Entity": "dim_product", "Type": 0}],
                  "Where": [{"Condition": {"In": {
                      "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}},
                                                  "Property": "product_name"}}],
                      "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}]
    p.add(visual("lineClusteredColumnComboChart", PAD, 84, 820, 300, z=40,
                 roles={"Category": [C("dim_product", "product_name")], "Y": [M(MS, "Gross Profit")],
                        "Y2": [M(MS, "Cumulative GP %")]},
                 sort=(M(MS, "Gross Profit"), "Descending"), filters=top50,
                 title="Top 50 products by gross profit, with cumulative share of all products",
                 alt="Pareto chart of the 50 most profitable products and their cumulative profit share"))
    kp = [("Products in Class A", "Class A products"), ("Class A Share of Products", "Share of products sold"),
          ("Products Sold", "Products sold")]
    for i, (m, lab) in enumerate(kp):
        p.add(card(856, 84 + i * 102, 400, 92, m, lab, z=50 + i))
    p.add(visual("tableEx", PAD, 396, W - 2 * PAD, 266, z=60,
                 roles={"Values": [C("dim_product", "product_name"), C("dim_product", "category"),
                                   M(MS, "Net Sales"), M(MS, "Gross Profit"), M(MS, "Gross Margin %"),
                                   M(MS, "Net Sales YoY %"), M(MS, "Cumulative GP %"), M(MS, "ABC Class")]},
                 sort=(M(MS, "Gross Profit"), "Descending"),
                 title="Every product: contribution and class (right-click a row > Drill through > Product Detail)",
                 alt="Table of products with sales, profit, margin, growth and ABC class"))
    p.add(textbox(PAD, 664, W - 2 * PAD, 26, [[(
        "Class A = products that together make up the first 80% of gross profit; B = the next 15%; C = the rest. "
        "Ranking runs across all products, as in SQL query a07.", NOTE)]], z=70))
    rep.pages.append(p)

    # 4 ---------------------------------------------------------------- Stores & regions
    p = Page("Stores & Regions", filters=[page_filter("dim_store", "channel", ["Physical store"])])
    header(p, "Stores & Regions", "Which stores and countries perform, measured fairly?", ("year",))
    p.add(visual("clusteredBarChart", PAD, 84, 400, 300, z=40,
                 roles={"Category": [C("dim_store", "country")], "Y": [M(MS, "Net Sales")]},
                 sort=(M(MS, "Net Sales"), "Descending"), objects=data_labels(),
                 title="Physical-store net sales by country", alt="Net sales by store country"))
    p.add(visual("scatterChart", 436, 84, 820, 300, z=41,
                 roles={"Category": [C("dim_store", "store_name")], "X": [M(MS, "Store Size m²")],
                        "Y": [M(MS, "Annualised Sales per m²")], "Size": [M(MS, "Net Sales")]},
                 title="Sales per m² falls with store size (size is the ratio's denominator)",
                 alt="Scatter of store size against annualised sales per square metre"))
    p.add(visual("tableEx", PAD, 396, W - 2 * PAD, 266, z=60,
                 roles={"Values": [C("dim_store", "store_name"), C("dim_store", "country"),
                                   C("dim_store", "square_meters"), M(MS, "Net Sales"),
                                   M(MS, "Annualised Sales per m²"), M(MS, "Gross Margin %"),
                                   M(MS, "Net Sales YoY %")]},
                 sort=(M(MS, "Annualised Sales per m²"), "Descending"),
                 title="Store league table: compare large stores with large stores",
                 alt="Table of stores with size, sales, sales per square metre, margin and growth"))
    p.add(textbox(PAD, 664, W - 2 * PAD, 26, [[(
        "Annualised sales per m² = net sales × 365 ÷ (m² × days open in the period). Bigger stores sell more per day "
        "but less per m², so rank stores within size bands.", NOTE)]], z=70))
    rep.pages.append(p)

    # 5 ---------------------------------------------------------------- Currency
    p = Page("Currency")
    header(p, "Currency", "How much of reported growth comes from exchange rates?", ())
    p.add(visual("clusteredColumnChart", PAD, 84, W - 2 * PAD, 300, z=40,
                 roles={"Category": [C("dim_date", "year")],
                        "Y": [M(MS, "Net Sales YoY %"), M(MS, "CC Growth %")]},
                 sort=(C("dim_date", "year"), "Ascending"), objects=data_labels(),
                 filters=[page_filter("dim_date", "year", list(range(2017, 2026)), name=uid("fy"))],
                 title="Reported vs constant-currency growth, by year",
                 alt="Columns comparing reported and constant-currency year-over-year growth"))
    p.add(visual("pivotTable", PAD, 396, W - 2 * PAD, 266, z=41,
                 roles={"Rows": [C("dim_currency", "currency_code")],
                        "Values": [M(MS, "Net Sales"), M(MS, "Net Sales Local"), M(MS, "Net Sales YoY %"),
                                   M(MS, "CC Growth %"), M(MS, "FX Impact pts")]},
                 filters=[page_filter("dim_date", "year", [2025], name=uid("fy25"))],
                 title="2025 by sales currency: reported vs constant-currency growth",
                 alt="Matrix of 2025 sales and growth by currency"))
    p.add(textbox(PAD, 664, W - 2 * PAD, 26, [[(
        "Constant currency restates this year's local-currency sales at last year's average rate. "
        "FX impact = reported growth − constant-currency growth.", NOTE)]], z=70))
    rep.pages.append(p)

    # 6 ---------------------------------------------------------------- Product detail (drill-through)
    p = Page("Product Detail", drillthrough=("dim_product", "product_name"))
    header(p, "Product Detail", "Drill-through: right-click a product on another page.", ("year",))
    kpi_row(p, 84, [("Net Sales", "Net sales"), ("Net Sales YoY %", "vs prior yr"),
                    ("Gross Profit", "Gross profit"), ("Gross Margin %", "Gross margin"), ("Units", "Units"),
                    ("Discount Rate", "Discount rate")])
    p.add(visual("lineChart", PAD, 196, 820, 250, z=40,
                 roles={"Category": [C("dim_date", "year_month")], "Y": [M(MS, "Net Sales")]},
                 title="Monthly net sales", alt="Monthly net sales for the selected product"))
    p.add(visual("clusteredBarChart", 856, 196, 400, 250, z=41,
                 roles={"Category": [C("dim_store", "channel")], "Y": [M(MS, "Net Sales")]},
                 objects=data_labels(), title="Net sales by channel", alt="Net sales by channel"))
    p.add(visual("clusteredColumnChart", PAD, 458, W - 2 * PAD, 200, z=42,
                 roles={"Category": [C("fact_sales", "discount_band")],
                        "Y": [M(MS, "Net Sales")]},
                 sort=(C("fact_sales", "discount_band"), "Ascending"), objects=data_labels(),
                 title="Net sales by discount band", alt="Net sales by discount band for the selected product"))
    rep.pages.append(p)

    # 7 ---------------------------------------------------------------- QA (hidden)
    p = Page("QA - Reconciliation", hidden=True)
    header(p, "QA – Reconciliation", "Compare with powerbi/KPI_RECONCILIATION_CHECKLIST.md (hidden page).", ())
    p.add(visual("tableEx", PAD, 84, W - 2 * PAD, 380, z=40,
                 roles={"Values": [C("dim_date", "year"), M(MS, "Net Sales"), M(MS, "Gross Profit"),
                                   M(MS, "Gross Margin %"), M(MS, "Orders"), M(MS, "AOV"),
                                   M(MS, "Discount Rate"), M(MS, "Net Sales YoY %"), M(MS, "CC Growth %")]},
                 sort=(C("dim_date", "year"), "Ascending"),
                 title="Yearly KPIs (compare with outputs/tables/a01_kpi_by_year.csv)", alt="Yearly KPI table"))
    p.add(visual("tableEx", PAD, 476, W - 2 * PAD, 190, z=41,
                 roles={"Values": [C("dim_date", "year"), M(MS, "PVM Price Effect"), M(MS, "PVM Volume Effect"),
                                   M(MS, "PVM Mix Effect"), M(MS, "PVM New Products"), M(MS, "PVM Lost Products"),
                                   M(MS, "PVM Check (should be 0)"), M(MS, "Lines Below Cost"),
                                   M(MS, "Products in Class A")]},
                 sort=(C("dim_date", "year"), "Ascending"),
                 filters=[page_filter("dim_date", "year", list(range(2017, 2026)), name=uid("qa-fy"))],
                 title="PVM and exception checks by year (compare with a06, a07, a11)", alt="PVM check table"))
    rep.pages.append(p)
    return rep


def main():
    write_project(OUT, NAME)
    build_model().write(OUT)
    build_report().write(OUT)
    print(f"Wrote {OUT / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()
