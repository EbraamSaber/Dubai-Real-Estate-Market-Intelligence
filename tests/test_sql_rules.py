"""SQL rules on tiny hand-made rows. These rows test the code only; they are never analysed."""
import datetime as dt

import duckdb
import pandas as pd
import pytest

from conftest import sql

NOW, BEFORE = dt.date(2026, 6, 1), dt.date(2025, 6, 1)


def sale(n, month=NOW, price=1_000_000, reg="Ready", usage="Residential", ptype="Unit", sub="Flat", area="TEST"):
    return [dict(transaction_id=f"{area}-{month}-{reg}-{sub}-{ptype}-{usage}-{price}-{i}", sale_date=month,
                 area_key=area, area_name=area.title(), project_name=None, reg_type=reg, usage=usage,
                 property_type=ptype, sub_type=sub, bedrooms=1, area_sqm=60.0, price_aed=price,
                 quality_flags=0) for i in range(n)]


def rent(n, month=NOW, amount=60_000, usage="Residential", ptype="Flat", units=1, area="TEST"):
    return [dict(month=month, area_key=area, area_name=area.title(), community=None, project=None,
                 rooms="1 B/R", ptype=ptype, usage=usage, sqft=646.0, annual_aed=amount, renewal=0,
                 units=units, lease_months=12, start_day=1, project_number=None) for _ in range(n)]


def build(sales, rents):
    con = duckdb.connect()
    con.execute(sql("schema"))
    for name, rows in (("stg_sale", sales), ("stg_rent", rents)):
        frame = pd.DataFrame(rows)
        con.register("frame", frame)
        date = "sale_date" if name == "stg_sale" else "month"
        con.execute(f"CREATE TABLE {name} AS SELECT * REPLACE (CAST({date} AS DATE) AS {date}) FROM frame")
        con.unregister("frame")
    con.execute("CREATE TABLE stg_sale_check (month DATE, type VARCHAR, area_key VARCHAR, community VARCHAR, "
                "usage VARCHAR, ptype VARCHAR, subtype VARCHAR, amount_aed DOUBLE)")
    for script in ("cleaning", "transformations", "sales_analysis", "rental_analysis", "investment_kpis"):
        con.execute(sql(script))
    return con


def one(con, query):
    return con.execute(query).fetchall()[0]


@pytest.mark.parametrize("kwargs, status", [
    (dict(), "home"),
    (dict(ptype="Villa", sub=None), "home"),
    (dict(ptype="Building", sub="Villa"), "home"),
    (dict(ptype="Land", sub="Villa"), "excluded"),
    (dict(usage="Commercial", sub="Office"), "excluded"),
    (dict(sub="Hotel Apartment"), "excluded"),
    (dict(usage="Other"), "excluded"),
    (dict(sub=None), "quarantine"),
])
def test_sale_scope(kwargs, status):
    con = build(sale(1, **kwargs), rent(1))
    assert one(con, "SELECT scope_status FROM sale_classified")[0] == status


@pytest.mark.parametrize("kwargs, status", [
    (dict(), "home"), (dict(ptype="Studio"), "home"), (dict(usage="Commercial"), "excluded"),
    (dict(units=3), "excluded"), (dict(ptype="Labor Camps"), "excluded"),
    (dict(ptype="Penthouse"), "quarantine"), (dict(usage=None), "quarantine"),
])
def test_rent_scope(kwargs, status):
    con = build(sale(1), rent(1, **kwargs))
    assert one(con, "SELECT scope_status FROM rent_classified")[0] == status


def test_yield_uses_ready_sales_and_matched_segments():
    con = build(sale(30, price=1_000_000) + sale(50, price=400_000, reg="Off-Plan"), rent(30))
    assert one(con, "SELECT gross_yield_pct FROM yield_area")[0] == pytest.approx(6.0)


def test_no_yield_below_minimum_sample():
    con = build(sale(29), rent(30))
    assert one(con, "SELECT count(*) FROM yield_segment")[0] == 0


def test_price_and_rent_growth_compare_like_with_like():
    sales = sale(30, price=1_100_000) + sale(30, month=BEFORE, price=1_000_000)
    rents = rent(30, amount=63_000) + rent(30, month=BEFORE, amount=60_000)
    con = build(sales, rents)
    assert one(con, "SELECT price_growth_pct FROM price_growth_area")[0] == pytest.approx(10.0)
    assert one(con, "SELECT rent_growth_pct FROM rent_growth_area")[0] == pytest.approx(5.0)


def test_implausible_rent_is_counted_but_not_in_the_median():
    con = build(sale(30), rent(30) + rent(5, amount=1))
    assert one(con, "SELECT contracts, median_rent FROM rent_area_month") == (35, 60_000)
