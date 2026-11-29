"""Load anomaly results into SQL (dbo.anomaly_hourly_score, dbo.anomaly_event) and reconcile.

Run from the repo root after src/anomaly/detect.py:  python src/database/load_anomalies.py
Idempotent (tables emptied and reloaded). Exits non-zero if the reconciliation fails.
"""
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pyodbc

SERVER = os.environ.get("GRIDSAGE_SERVER", r"(localdb)\MSSQLLocalDB")
CONN = (f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE=GridSage;"
        "Trusted_Connection=yes;TrustServerCertificate=yes")


def nn(v, nd=2):
    return None if pd.isna(v) else round(float(v), nd)


def naive(t, tz):
    return pd.Timestamp(t).tz_convert(tz).tz_localize(None).to_pydatetime()


def main() -> int:
    s = pd.read_parquet("data/processed/anomaly_scores.parquet")
    e = pd.read_parquet("data/processed/anomaly_events.parquet")
    cn = pyodbc.connect(CONN, timeout=15)
    cur = cn.cursor()
    for batch in re.split(r"^\s*GO\s*$", Path("sql/schema/003_anomaly_tables.sql").read_text(encoding="utf-8"), flags=re.M | re.I):
        if batch.strip():
            cur.execute(batch)
    cur.execute("DELETE FROM dbo.anomaly_hourly_score")
    cur.execute("DELETE FROM dbo.anomaly_event")
    cur.fast_executemany = True
    ts = s.index.tz_convert("UTC").tz_localize(None)
    cur.executemany("INSERT INTO dbo.anomaly_hourly_score VALUES (?,?,?,?,?)",
                    [(t.to_pydatetime(), nn(r.expected_load_mw), nn(r.residual_mw), nn(r.robust_z, 3), bool(r.is_anomaly))
                     for t, r in zip(ts, s.itertuples())])
    cur.executemany("INSERT INTO dbo.anomaly_event VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(int(r.event_id), r.method, r.series, r.direction, naive(r.start_utc, "UTC"), naive(r.end_utc, "UTC"),
                      naive(r.start_local, "Europe/Berlin"), naive(r.end_local, "Europe/Berlin"), int(r.n_hours),
                      nn(r.max_abs_z, 3), nn(r.mean_residual_mw), nn(r.mean_residual_pct, 3), r.detail, r.known_context)
                     for r in e.itertuples()])
    cn.commit()

    checks = []
    n = cur.execute("SELECT COUNT(*), SUM(CAST(is_anomaly AS INT)) FROM dbo.anomaly_hourly_score").fetchone()
    checks.append(("hourly rows and anomaly count", n[0] == len(s) and n[1] == int(s.is_anomaly.sum()), f"{n[0]} rows, {n[1]} flagged"))
    by = dict(cur.execute("SELECT method, COUNT(*) FROM dbo.anomaly_event GROUP BY method").fetchall())
    checks.append(("events per method", by == e.method.value_counts().to_dict(), str(by)))
    # the SQL residual must equal actual - expected using the fact table's load
    bad = cur.execute("""SELECT COUNT(*) FROM dbo.anomaly_hourly_score a JOIN dbo.fact_energy_hourly f
                         ON f.timestamp_utc = a.timestamp_utc
                         WHERE a.expected_load_mw IS NOT NULL AND ABS(f.load_mw - a.expected_load_mw - a.residual_mw) > 0.02""").fetchone()[0]
    checks.append(("residual = fact load - expected", bad == 0, f"{bad} mismatches"))
    for name, ok, det in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name} ({det})")
    cn.close()
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
