"""Load forecast back-test results into SQL (table dbo.forecast_backtest_hourly) and reconcile.

Run from the repo root after src/forecasting/run_backtest.py:  python src/database/load_forecasts.py
Idempotent: the table is emptied and reloaded. Exits non-zero if the reconciliation fails.
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc

SERVER = os.environ.get("GRIDSAGE_SERVER", r"(localdb)\MSSQLLocalDB")
CONN = (f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE=GridSage;"
        "Trusted_Connection=yes;TrustServerCertificate=yes")


def main() -> int:
    bt = pd.read_parquet("data/processed/forecasts_backtest.parquet")
    long = (bt.melt(id_vars=["fold"], value_vars=[c for c in bt if c.startswith("pred_")],
                    var_name="model", value_name="predicted_mw", ignore_index=False))
    long["model"] = long.model.str[5:]
    ts = long.index.tz_convert("UTC").tz_localize(None)
    rows = [(t.to_pydatetime(), f, m, None if pd.isna(v) else round(float(v), 2))
            for t, f, m, v in zip(ts, long.fold, long.model, long.predicted_mw)]

    cn = pyodbc.connect(CONN, timeout=15)
    cur = cn.cursor()
    for batch in re.split(r"^\s*GO\s*$", Path("sql/schema/002_forecast_tables.sql").read_text(encoding="utf-8"), flags=re.M | re.I):
        if batch.strip():
            cur.execute(batch)
    cur.execute("DELETE FROM dbo.forecast_backtest_hourly")
    cur.fast_executemany = True
    cur.executemany("INSERT INTO dbo.forecast_backtest_hourly VALUES (?,?,?,?)", rows)
    cn.commit()

    # reconcile: row count and per fold/model MAPE vs docs/forecast_results.csv
    n = cur.execute("SELECT COUNT(*) FROM dbo.forecast_backtest_hourly").fetchone()[0]
    ok = n == len(rows)
    print(f"[{'PASS' if ok else 'FAIL'}] rows {n} vs {len(rows)}")
    sql = pd.DataFrame.from_records(cur.execute(
        """WITH common AS (   -- hours where every model has a prediction (same rule as the back-test scoring)
               SELECT timestamp_utc, fold FROM dbo.forecast_backtest_hourly GROUP BY timestamp_utc, fold
               HAVING COUNT(predicted_mw) = COUNT(*))
           SELECT p.fold, p.model, 100.0 * AVG(ABS(f.load_mw - p.predicted_mw) / f.load_mw) AS mape
           FROM dbo.forecast_backtest_hourly p
           JOIN common c ON c.timestamp_utc = p.timestamp_utc AND c.fold = p.fold
           JOIN dbo.fact_energy_hourly f ON f.timestamp_utc = p.timestamp_utc
           WHERE f.load_mw IS NOT NULL GROUP BY p.fold, p.model""").fetchall(), columns=["fold", "model", "mape"])
    sql["mape"] = sql.mape.astype(float)
    ref = pd.read_csv("docs/forecast_results.csv")[["fold", "model", "mape_pct"]]
    m = ref.merge(sql, on=["fold", "model"])
    same = len(m) == len(ref) and bool(np.allclose(m.mape_pct, m.mape, atol=0.001))
    print(f"[{'PASS' if same else 'FAIL'}] MAPE per fold/model in SQL matches docs/forecast_results.csv ({len(m)} pairs)")
    cn.close()
    return 0 if ok and same else 1


if __name__ == "__main__":
    sys.exit(main())
