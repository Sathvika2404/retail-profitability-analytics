"""Automated validation for the retail analytics pipeline.

Two kinds of tests:
  1. The SQL validation suite (sql/04_validation.sql) must report zero errors.
  2. Independent recomputation: headline KPIs are recomputed in pandas directly from
     the RAW CSV files (not from the SQL model) and compared with the SQL outputs.
     If SQL logic and pandas logic agree, a mistake would have to be made the same
     way twice, in two different languages.

Run:  python -m pytest -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
import run_pipeline  # noqa: E402

RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="session")
def con(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "test.duckdb"
    c = run_pipeline.build(db)
    yield c
    c.close()


@pytest.fixture(scope="session")
def raw():
    s = pd.read_csv(RAW / "sales.csv", parse_dates=["OrderDate", "DeliveryDate"])
    s["net"] = s.Quantity * s.NetPrice
    s["gross"] = s.Quantity * s.UnitPrice
    s["gp"] = s.Quantity * (s.NetPrice - s.UnitCost)
    s["year"] = s.OrderDate.dt.year
    return s


def q(con, sql):
    return con.execute(sql).df()


# ---------------------------------------------------------------- SQL validation suite
def test_sql_validation_has_no_errors(con):
    v = q(con, "SELECT * FROM validation_results")
    failed = v[(v.severity == "error") & (v.failures != 0)]
    assert failed.empty, f"Failed checks:\n{failed.to_string()}"


def test_documented_warnings_are_the_expected_ones(con):
    v = q(con, "SELECT * FROM validation_results WHERE severity = 'warn' AND failures <> 0")
    # Exactly one known data-quality issue: a store with a close date but blank status.
    assert v.check_name.tolist() == ["DQ store has close date but blank status (inferred Closed)"]
    assert int(v.failures.iloc[0]) == 1


# ---------------------------------------------------------------- independent recomputation
def test_total_net_sales_and_profit_match_raw(con, raw):
    sql = q(con, "SELECT SUM(net_sales_usd) n, SUM(gross_profit_usd) g FROM fact_sales").iloc[0]
    assert float(sql.n) == pytest.approx(raw.net.sum(), abs=0.01)
    assert float(sql.g) == pytest.approx(raw.gp.sum(), abs=0.01)


def test_yearly_kpis_match_raw(con, raw):
    a01 = q(con, "SELECT * FROM a01_kpi_by_year ORDER BY year").set_index("year")
    by_year = raw.groupby("year").agg(net=("net", "sum"), gp=("gp", "sum"), orders=("OrderKey", "nunique"))
    order_value = raw.groupby(["year", "OrderKey"]).net.sum().groupby("year").mean()
    for y in by_year.index:
        assert float(a01.loc[y, "net_sales"]) == pytest.approx(by_year.loc[y, "net"], abs=0.01)
        assert float(a01.loc[y, "gross_profit"]) == pytest.approx(by_year.loc[y, "gp"], abs=0.01)
        assert int(a01.loc[y, "orders"]) == by_year.loc[y, "orders"]
        assert float(a01.loc[y, "avg_order_value"]) == pytest.approx(order_value.loc[y], abs=0.01)
    yoy_2025 = by_year.loc[2025, "net"] / by_year.loc[2024, "net"] - 1
    assert float(a01.loc[2025, "net_sales_yoy"]) == pytest.approx(yoy_2025, abs=1e-6)


def test_discount_bands_match_raw(con, raw):
    r = raw[raw.year.between(2017, 2025)].copy()
    d = (1 - r.NetPrice / r.UnitPrice).round(6)  # model stores discount_pct as DECIMAL(9,6)
    r["band"] = np.select([d == 0, d <= 0.05, d <= 0.10], ["0. No discount", "1. 0–5%", "2. 5–10%"], "3. 10–15%")
    exp = r.groupby("band").agg(lines=("net", "size"), net=("net", "sum"), gp=("gp", "sum"))
    a05 = q(con, "SELECT * FROM a05_discount_depth").set_index("discount_band")
    for band in exp.index:
        assert int(a05.loc[band, "order_lines"]) == exp.loc[band, "lines"]
        assert float(a05.loc[band, "gross_margin_pct"]) == pytest.approx(exp.loc[band, "gp"] / exp.loc[band, "net"], abs=1e-6)


def test_price_volume_mix_2025_matches_independent_calc(con, raw):
    p = raw[raw.year.isin([2024, 2025])].groupby(["year", "ProductKey"]).agg(q=("Quantity", "sum"), r=("net", "sum"))
    a, b = p.loc[2024], p.loc[2025]
    cont = a.index.intersection(b.index)
    p0, p1 = a.r / a.q, b.r / b.q
    p0bar = a.loc[cont, "r"].sum() / a.loc[cont, "q"].sum()
    price = (b.loc[cont, "q"] * (p1[cont] - p0[cont])).sum()
    volume = (b.loc[cont, "q"].sum() - a.loc[cont, "q"].sum()) * p0bar
    mix = (b.loc[cont, "q"] * p0[cont]).sum() - b.loc[cont, "q"].sum() * p0bar
    new = b.loc[b.index.difference(a.index), "r"].sum()
    lost = -a.loc[a.index.difference(b.index), "r"].sum()
    row = q(con, "SELECT * FROM a06_price_volume_mix WHERE compare_year = 2025").iloc[0]
    for col, val in [("price_effect", price), ("volume_effect", volume), ("mix_effect", mix),
                     ("new_product_effect", new), ("lost_product_effect", lost)]:
        assert float(row[col]) == pytest.approx(val, abs=0.05), col
    assert price + volume + mix + new + lost == pytest.approx(b.r.sum() - a.r.sum(), abs=0.01)


def test_pareto_a_class_matches_raw(con, raw):
    gp = raw[raw.year == 2025].groupby("ProductKey").gp.sum().sort_values(ascending=False, kind="mergesort")
    # tie-break by product key ascending, as in SQL
    gp = gp.reset_index().sort_values(["gp", "ProductKey"], ascending=[False, True]).set_index("ProductKey").gp
    cum_before = gp.cumsum().shift(fill_value=0) / gp.sum()
    expected_a = int((cum_before < 0.80).sum())
    got_a = int(q(con, "SELECT COUNT(*) n FROM a07_product_pareto WHERE abc_class = 'A'").n.iloc[0])
    assert got_a == expected_a


def test_constant_currency_growth_2025_matches_raw(con, raw):
    r = raw[raw.year.isin([2024, 2025])].copy()
    r["local"] = r.net * r.ExchangeRate
    g = r.groupby(["year", "CurrencyCode"]).agg(usd=("net", "sum"), lcl=("local", "sum"))
    rate24 = g.loc[2024, "lcl"] / g.loc[2024, "usd"]
    cc = (g.loc[2025, "lcl"] / rate24).sum()
    expected = cc / g.loc[2024, "usd"].sum() - 1
    got = q(con, "SELECT constant_currency_growth g FROM a09_currency_adjusted WHERE year = 2025 AND currency_code = 'ALL'").g.iloc[0]
    assert float(got) == pytest.approx(expected, abs=1e-6)


def test_no_personal_attributes_in_customer_dimension(con):
    cols = set(q(con, "SELECT * FROM dim_customer LIMIT 0").columns)
    forbidden = {"givenname", "surname", "streetaddress", "birthday", "latitude", "longitude", "company", "vehicle"}
    assert not ({c.lower() for c in cols} & forbidden)
