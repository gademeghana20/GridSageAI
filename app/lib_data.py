"""Cached loaders for the file-based app snapshot (built by src/app_data/build_snapshot.py)."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("GRIDSAGE_DATA_DIR", ROOT / "data" / "app"))
TABLES = ["hourly", "daily", "forecasts", "forecast_metrics", "anomaly_scores", "anomaly_events",
          "anomaly_injection", "kpis_by_year"]

MODEL_NAMES = {
    "gradient_boosting": "Gradient boosting (ours)",
    "hybrid_entsoe_plus_gb": "Hybrid: ENTSO-E + correction",
    "entsoe_day_ahead": "ENTSO-E official forecast",
    "ridge": "Linear (ridge)",
    "seasonal_naive_168h": "Same hour last week",
    "ma_same_hour_4w": "Avg same hour, last 4 weeks",
    "naive_48h": "Same hour 2 days ago",
}
FOLD_NAMES = {"validation": "2018 (validation)", "test_2019": "2019 (test year)", "test_2020": "Jan-Sep 2020 (COVID-19 period)"}


def snapshot_ok() -> bool:
    return all((DATA_DIR / f"{t}.parquet").exists() for t in TABLES)


def require_snapshot():
    if not snapshot_ok():
        st.error(f"Data snapshot not found in `{DATA_DIR}`. Build it with `python src/app_data/build_snapshot.py`.")
        st.stop()


@st.cache_data(show_spinner=False)
def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / f"{name}.parquet")


@st.cache_data(show_spinner=False)
def manifest() -> dict:
    p = DATA_DIR / "manifest.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
