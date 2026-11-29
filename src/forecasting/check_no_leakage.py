"""Leakage check: features for local day D must not change when all load after the end of D-2 is removed.

Run from the repo root:  python src/forecasting/check_no_leakage.py   (exits non-zero on failure)
Tests several days including DST-change days and a holiday.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import build_features  # noqa: E402

DAYS = ["2019-03-31", "2019-06-12", "2019-10-27", "2019-12-25", "2020-04-13", "2020-09-30"]


def main() -> int:
    h = pd.read_parquet("data/processed/de_hourly.parquet")
    full = build_features(h)
    local_day = pd.DatetimeIndex(h.timestamp_local).tz_localize(None).normalize()
    ok_all = True
    for d in map(pd.Timestamp, DAYS):
        cut = h.copy()
        cut.loc[local_day > d - pd.Timedelta(days=2), "load_mw"] = np.nan   # hide everything after end of D-2
        trunc = build_features(cut)
        rows = full.date_local == d
        a, b = full[rows].drop(columns="date_local"), trunc[rows].drop(columns="date_local")
        same = np.allclose(a.values.astype(float), b.values.astype(float), equal_nan=True)
        ok_all &= same
        print(f"[{'PASS' if same else 'FAIL'}] {d.date()} ({rows.sum()} hours): features identical with data hidden after D-2")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
