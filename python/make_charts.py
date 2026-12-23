"""Render static charts (SVG) and the compact web-data JSON from pipeline outputs.

Reads only outputs/tables/*.csv and outputs/results.json, so every chart is
traceable to a SQL result. Run after run_pipeline.py.

Usage:  python python/make_charts.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
WEB = ROOT / "outputs" / "web"

NAVY, ACCENT, BRASS, GREY, LIGHT, INK, MUTED = "#0B1F3A", "#1F4E9A", "#B08D57", "#94A3B8", "#CBD5E1", "#0B1F3A", "#5B6B82"
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
    "font.size": 10, "axes.edgecolor": LIGHT, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "semibold", "axes.titlesize": 12,
    "axes.titlecolor": INK, "axes.titlelocation": "left", "svg.fonttype": "none", "figure.dpi": 100,
})
millions = FuncFormatter(lambda v, _: f"${v / 1e6:,.0f}M")


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    fig.savefig(CHARTS / f"{name}.png", bbox_inches="tight", dpi=160)
    plt.close(fig)


def annual(a01):
    full = a01[a01.is_full_year]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(full.year.astype(str), full.net_sales, color=ACCENT, label="Net sales")
    ax.bar(full.year.astype(str), full.gross_profit, color=NAVY, width=0.45, label="Gross profit")
    ax.yaxis.set_major_formatter(millions)
    ax.set_title("Net sales and gross profit by year (full years 2017–2025)")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="y", color=LIGHT, linewidth=0.6)
    ax.set_axisbelow(True)
    save(fig, "01_annual_sales_profit")


def pvm(a06):
    r = a06[a06.compare_year == 2025].iloc[0]
    steps = [("Net sales 2024", r.net_sales_base, "total"), ("Price", r.price_effect, "d"), ("Volume", r.volume_effect, "d"),
             ("Mix", r.mix_effect, "d"), ("New products", r.new_product_effect, "d"),
             ("Lost products", r.lost_product_effect, "d"), ("Net sales 2025", r.net_sales_compare, "total")]
    fig, ax = plt.subplots(figsize=(8, 4))
    running = 0
    for i, (label, val, kind) in enumerate(steps):
        if kind == "total":
            ax.bar(i, val, color=NAVY)
            running = val
            ax.text(i, val, f"${val / 1e6:,.2f}M", ha="center", va="bottom", fontsize=9, color=INK)
        else:
            bottom = running if val >= 0 else running + val
            ax.bar(i, abs(val), bottom=bottom, color=ACCENT if val >= 0 else BRASS)
            ax.text(i, running + max(val, 0), f"{'+' if val >= 0 else '−'}${abs(val) / 1e6:,.2f}M", ha="center", va="bottom", fontsize=9, color=INK)
            running += val
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], rotation=0, fontsize=8.5)
    lo = min(r.net_sales_base, r.net_sales_compare) * 0.9
    ax.set_ylim(lo, max(r.net_sales_base, r.net_sales_compare) * 1.04)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1e6:,.0f}M"))
    ax.set_title("Price–volume–mix bridge: net sales 2024 → 2025 (axis truncated)")
    save(fig, "02_pvm_bridge_2025")


def discount(a05):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    labels = [b.split(". ", 1)[1] for b in a05.discount_band]
    ax.bar(labels, a05.gross_margin_pct, color=[NAVY, ACCENT, ACCENT, BRASS])
    for i, (m, u) in enumerate(zip(a05.gross_margin_pct, a05.avg_units_per_line)):
        ax.text(i, m, f"{m:.1%} margin\n{u:.2f} units/line", ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_ylim(0.4, 0.64)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_title("Gross margin by discount depth, 2017–2025 (axis truncated; association, not causation)")
    save(fig, "03_discount_depth")


def pareto(a07):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(a07.cum_product_share, a07.cum_profit_share, color=ACCENT, linewidth=2)
    a = a07[a07.abc_class == "A"].cum_product_share.max()
    ax.axvline(a, color=BRASS, linestyle="--", linewidth=1)
    ax.axhline(0.8, color=GREY, linestyle=":", linewidth=1)
    ax.text(a + 0.01, 0.35, f"{a:.0%} of products\n= 80% of gross profit", color=INK, fontsize=9)
    ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Share of products sold (ranked by gross profit)")
    ax.set_ylabel("Cumulative share of gross profit")
    ax.set_title("Product contribution (Pareto), 2025")
    save(fig, "04_pareto_2025")


def stores(a08):
    d = a08.sort_values("annualised_sales_per_m2")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = [BRASS if q == 1 else (NAVY if q == 4 else GREY) for q in d.productivity_quartile]
    ax.barh(range(len(d)), d.annualised_sales_per_m2, color=colors)
    ax.set_yticks([])
    ax.set_xlabel("Annualised net sales per m² (USD), 2025")
    ax.set_title(f"Store productivity: {len(d)} physical stores (gold = bottom quartile, navy = top)")
    save(fig, "05_store_productivity_2025")


def thumbnail(a01):
    full = a01[a01.is_full_year]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.bar(full.year.astype(str), full.net_sales, color=ACCENT)
    ax.plot(full.year.astype(str), full.gross_profit, color=BRASS, linewidth=2.5, marker="o", markersize=4)
    ax.yaxis.set_major_formatter(millions)
    ax.tick_params(labelsize=8)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(LIGHT)
    fig.patch.set_facecolor("#F5F7FA")
    ax.set_facecolor("#F5F7FA")
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / "thumbnail.svg", metadata={"Date": None})
    plt.close(fig)


def web_json(a01, a03, a05, a06, results):
    full = a01[a01.is_full_year]
    pv = a06[a06.compare_year == 2025].iloc[0]
    data = {
        "annual": {"type": "bar", "title": "Net sales and gross profit by year (USD)", "format": "usd_m",
                   "labels": full.year.astype(str).tolist(),
                   "series": [{"name": "Net sales", "values": full.net_sales.round(2).tolist()},
                              {"name": "Gross profit", "values": full.gross_profit.round(2).tolist()}]},
        "category": {"type": "hbar", "title": "Gross profit by category, 2025 (USD)", "format": "usd_m",
                     "labels": a03.category.tolist(),
                     "series": [{"name": "Gross profit 2025", "values": a03.gross_profit_2025.round(2).tolist()}]},
        "pvm": {"type": "bar", "title": "Net sales change 2024 → 2025 by driver (USD)", "format": "usd_m",
                "labels": ["Price", "Volume", "Mix", "New products", "Lost products"],
                "series": [{"name": "Effect", "values": [round(float(pv[c]), 2) for c in
                            ["price_effect", "volume_effect", "mix_effect", "new_product_effect", "lost_product_effect"]]}]},
        "discount": {"type": "bar", "title": "Gross margin by discount depth, 2017–2025", "format": "pct",
                     "labels": [b.split(". ", 1)[1] for b in a05.discount_band],
                     "series": [{"name": "Gross margin", "values": a05.gross_margin_pct.round(4).tolist()}]},
    }
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "retail-profitability.json").write_text(json.dumps(data, indent=1), encoding="utf-8")


def main():
    a01 = pd.read_csv(T / "a01_kpi_by_year.csv")
    a03 = pd.read_csv(T / "a03_category_performance.csv")
    a05 = pd.read_csv(T / "a05_discount_depth.csv")
    a06 = pd.read_csv(T / "a06_price_volume_mix.csv")
    a07 = pd.read_csv(T / "a07_product_pareto.csv")
    a08 = pd.read_csv(T / "a08_store_productivity.csv")
    results = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
    annual(a01); pvm(a06); discount(a05); pareto(a07); stores(a08); thumbnail(a01)
    web_json(a01, a03, a05, a06, results)
    print(f"Charts written to {CHARTS}; web data to {WEB}")


if __name__ == "__main__":
    main()
