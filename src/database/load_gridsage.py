"""Create the GridSage database (if needed), build the schema and load the cleaned Germany data.

Run from the repo root with the venv active:  python src/database/load_gridsage.py
Server defaults to (localdb)\\MSSQLLocalDB with Windows authentication; override with env GRIDSAGE_SERVER.
Idempotent: the fact, dimension and metadata tables are emptied and reloaded.
"""
import hashlib
import os
import re
from pathlib import Path

import pandas as pd
import pyodbc

SERVER = os.environ.get("GRIDSAGE_SERVER", r"(localdb)\MSSQLLocalDB")
DB = "GridSage"
DRIVER = "ODBC Driver 18 for SQL Server"
CONN = f"DRIVER={{{DRIVER}}};SERVER={SERVER};Trusted_Connection=yes;TrustServerCertificate=yes"
RAW = Path("data/raw/opsd/time_series_60min_singleindex.csv")
CLEAN = Path("data/processed/de_hourly.parquet")


def run_script(cur, path: Path) -> None:
    for batch in re.split(r"^\s*GO\s*$", path.read_text(encoding="utf-8"), flags=re.M | re.I):
        if batch.strip():
            cur.execute(batch)


def nn(v):
    return None if pd.isna(v) else float(v)


def main() -> None:
    master = pyodbc.connect(CONN + ";DATABASE=master", autocommit=True, timeout=15)
    master.cursor().execute(f"IF DB_ID('{DB}') IS NULL CREATE DATABASE {DB}")
    master.close()

    cn = pyodbc.connect(CONN + f";DATABASE={DB}", timeout=15)
    cur = cn.cursor()
    run_script(cur, Path("sql/schema/001_create_tables.sql"))
    cn.commit()

    df = pd.read_parquet(CLEAN)
    sha = hashlib.sha256(RAW.read_bytes()).hexdigest()

    # reload: children first (forecast results reference the fact table; re-run load_forecasts.py afterwards)
    cur.execute("IF OBJECT_ID('dbo.forecast_backtest_hourly') IS NOT NULL DELETE FROM dbo.forecast_backtest_hourly")
    cur.execute("IF OBJECT_ID('dbo.anomaly_hourly_score') IS NOT NULL DELETE FROM dbo.anomaly_hourly_score")
    cur.execute("DELETE FROM dbo.fact_energy_hourly")
    cur.execute("DELETE FROM dbo.dim_date")
    cur.execute("DELETE FROM dbo.dataset_metadata")
    utc_naive = df.index.tz_convert("UTC").tz_localize(None)
    cur.execute(
        """INSERT INTO dbo.dataset_metadata (dataset_name, source_org, source_url, version_label, file_sha256,
               geographic_scope, measurement_freq, license_status, data_start_utc, data_end_utc)
           OUTPUT INSERTED.dataset_id VALUES (?,?,?,?,?,?,?,?,?,?)""",
        "OPSD time series (hourly), Germany", "Open Power System Data (source: ENTSO-E Transparency)",
        "https://data.open-power-system-data.org/time_series/2020-10-06", "2020-10-06", sha,
        "Germany (national); price: DE-LU bidding zone", "hourly",
        "UNCONFIRMED - verify OPSD/ENTSO-E terms before publishing derived data",
        utc_naive.min().to_pydatetime(), utc_naive.max().to_pydatetime(),
    )
    dataset_id = cur.fetchone()[0]

    local_naive = pd.DatetimeIndex(df["timestamp_local"]).tz_localize(None)
    days = pd.DatetimeIndex(local_naive.normalize().unique()).sort_values()
    date_rows = [
        (int(d.strftime("%Y%m%d")), d.date(), d.year, d.quarter, d.month, d.strftime("%B"), d.day,
         d.day_of_week, d.strftime("%A"), bool(d.day_of_week >= 5))
        for d in days
    ]
    cur.fast_executemany = True
    cur.executemany("INSERT INTO dbo.dim_date VALUES (?,?,?,?,?,?,?,?,?,?)", date_rows)

    offset_min = ((local_naive - utc_naive).total_seconds() // 60).astype(int)
    fact = []
    for i, (_, r) in enumerate(df.iterrows()):
        fact.append((
            utc_naive[i].to_pydatetime(), dataset_id, int(local_naive[i].strftime("%Y%m%d")),
            local_naive[i].to_pydatetime(), int(offset_min[i]), int(r.hour_local),
            nn(r.load_mw), nn(r.load_forecast_mw), nn(r.solar_mw), nn(r.wind_mw), nn(r.wind_onshore_mw),
            nn(r.wind_offshore_mw), nn(r.price_eur_mwh), nn(r.solar_wind_mw), nn(r.solar_wind_pct_of_load),
            bool(r.flag_solar_masked), bool(r.flag_filled_solar_mw), bool(r.flag_filled_wind_mw),
            bool(r.flag_filled_wind_onshore_mw), bool(r.flag_filled_wind_offshore_mw),
        ))
    cur.executemany("INSERT INTO dbo.fact_energy_hourly VALUES (" + ",".join("?" * 20) + ")", fact)
    cn.commit()
    for t in ("dataset_metadata", "dim_date", "fact_energy_hourly"):
        print(t, cur.execute(f"SELECT COUNT(*) FROM dbo.{t}").fetchone()[0])
    cn.close()


if __name__ == "__main__":
    main()
