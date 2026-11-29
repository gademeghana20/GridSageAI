"""Reconcile the GridSage SQL database against Python (cleaned parquet) and the raw CSV.

Run from the repo root with the venv active:  python src/database/validate_load.py
Exits non-zero if any check fails.
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import pyodbc

SERVER = os.environ.get("GRIDSAGE_SERVER", r"(localdb)\MSSQLLocalDB")
CONN = (f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE=GridSage;"
        "Trusted_Connection=yes;TrustServerCertificate=yes")
warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")  # plain pyodbc is fine for read-only checks
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def main() -> int:
    cn = pyodbc.connect(CONN, timeout=15)
    q = lambda sql: pd.read_sql(sql, cn)
    py = pd.read_parquet("data/processed/de_hourly.parquet")
    raw = pd.read_csv("data/raw/opsd/time_series_60min_singleindex.csv", parse_dates=["utc_timestamp"]).set_index("utc_timestamp")

    # 1. row counts and range
    n = q("SELECT COUNT(*) n, MIN(timestamp_utc) mn, MAX(timestamp_utc) mx FROM dbo.fact_energy_hourly").iloc[0]
    check("row count SQL == Python", n.n == len(py), f"({n.n} vs {len(py)})")
    check("time range", pd.Timestamp(n.mn, tz="UTC") == py.index.min() and pd.Timestamp(n.mx, tz="UTC") == py.index.max())
    check("dim_date keys referenced", q("SELECT COUNT(*) c FROM dbo.fact_energy_hourly f LEFT JOIN dbo.dim_date d ON d.date_key=f.date_key WHERE d.date_key IS NULL").c[0] == 0)

    # 2. per-column non-null counts, sums and extremes
    cols = ["load_mw", "load_forecast_mw", "solar_mw", "wind_mw", "wind_onshore_mw", "wind_offshore_mw", "price_eur_mwh", "solar_wind_mw"]
    for c in cols:
        s = q(f"SELECT COUNT({c}) n, SUM(CAST({c} AS FLOAT)) s, MIN({c}) mn, MAX({c}) mx FROM dbo.fact_energy_hourly").iloc[0]
        p = py[c].dropna()
        ok = (s.n == len(p)) and np.isclose(s.s, p.sum(), rtol=1e-9, atol=0.01 * len(p)) and np.isclose(s.mn, p.min(), atol=0.005) and np.isclose(s.mx, p.max(), atol=0.005)
        check(f"{c}: count/sum/min/max", ok, f"(n={s.n}, sum_sql={s.s:.2f}, sum_py={p.sum():.2f})")

    # 3. flags
    for sql_c, py_c in [("flag_solar_masked", "flag_solar_masked"), ("flag_filled_solar", "flag_filled_solar_mw"),
                        ("flag_filled_wind", "flag_filled_wind_mw"), ("flag_filled_wind_offshore", "flag_filled_wind_offshore_mw")]:
        v = q(f"SELECT SUM(CAST({sql_c} AS INT)) v FROM dbo.fact_energy_hourly").v[0]
        check(f"flag {sql_c}", v == int(py[py_c].sum()), f"({v})")

    # 4. independent: annual mean load straight from the RAW csv vs SQL (UTC year)
    a = raw["DE_load_actual_entsoe_transparency"].loc["2015-01-01":].groupby(lambda t: t.year).mean()
    b = q("SELECT YEAR(timestamp_utc) y, AVG(CAST(load_mw AS FLOAT)) m FROM dbo.fact_energy_hourly GROUP BY YEAR(timestamp_utc)").set_index("y").m
    check("annual mean load SQL == raw CSV", bool(np.allclose(a.sort_index().values, b.sort_index().values, atol=0.01)))

    # 5. daily aggregation: SQL view vs pandas groupby on LOCAL date, complete days
    d = q("SELECT date_local, hours_in_data, is_complete_day, avg_load_mw, peak_load_mw FROM dbo.vw_daily_energy")
    d["date_local"] = pd.to_datetime(d.date_local)
    pd_day = py.groupby(pd.DatetimeIndex(py.timestamp_local).tz_localize(None).normalize())["load_mw"].agg(["mean", "max", "size"])
    m = d.merge(pd_day, left_on="date_local", right_index=True)
    check("daily views: every date matched", len(m) == len(d) == len(pd_day))
    check("daily avg/peak load match", bool(np.allclose(m.avg_load_mw, m["mean"], atol=0.01) and np.allclose(m.peak_load_mw, m["max"], atol=0.01)))
    check("hours_in_data match", bool((m.hours_in_data == m["size"]).all()))
    hrs = d.groupby("hours_in_data").is_complete_day.agg(["count", "sum"])
    print(hrs.to_string())
    check("incomplete days are exactly the 2 partial boundary days", int((d.is_complete_day == 0).sum()) == 2,
          f"({d.loc[d.is_complete_day == 0, 'date_local'].dt.date.astype(str).tolist()})")

    # 6. DST handling in local time columns
    off = q("SELECT utc_offset_min, COUNT(*) c FROM dbo.fact_energy_hourly GROUP BY utc_offset_min ORDER BY 1")
    check("utc offsets only 60/120", set(off.utc_offset_min) == {60, 120}, f"({dict(zip(off.utc_offset_min, off.c))})")

    # 7. monthly view vs python (complete days)
    mo = q("SELECT [year], [month], avg_load_mw FROM dbo.vw_monthly_energy")
    cd = d[d.is_complete_day == 1].assign(y=lambda x: x.date_local.dt.year, mth=lambda x: x.date_local.dt.month)
    exp = cd.groupby(["y", "mth"]).avg_load_mw.mean().reset_index()
    mm = mo.merge(exp, left_on=["year", "month"], right_on=["y", "mth"], suffixes=("_view", "_py"))
    check("monthly view matches python", len(mm) == len(mo) == len(exp) and bool(np.allclose(mm.avg_load_mw_view, mm.avg_load_mw_py, atol=0.01)))

    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
