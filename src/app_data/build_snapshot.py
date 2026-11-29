"""Build the compact, file-based data snapshot the Streamlit app reads (no database needed at runtime).

Run from the repo root after the pipeline (cleaning, back-test, anomaly detection):
    python src/app_data/build_snapshot.py
Writes data/app/*.parquet and data/app/manifest.json. data/app/ is git-ignored until the data licence is
confirmed (see docs/dataset_documentation.md); the deployment phase decides how the snapshot is shipped.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

OUT = Path("data/app")
RAW = Path("data/raw/opsd/time_series_60min_singleindex.csv")
FORECAST_MODELS = ["gradient_boosting", "entsoe_day_ahead", "hybrid_entsoe_plus_gb", "seasonal_naive_168h", "ridge"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    h = pd.read_parquet("data/processed/de_hourly.parquet")
    local = pd.DatetimeIndex(h.timestamp_local)

    hourly = pd.DataFrame({
        "timestamp_utc": h.index.tz_localize(None),
        "timestamp_local": local.tz_localize(None),
        "date_local": local.tz_localize(None).normalize(),
        "year": h.year, "month": h.month, "hour_local": h.hour_local, "day_of_week": h.day_of_week,
        "is_weekend": h.is_weekend.astype(bool),
        "load_mw": h.load_mw, "load_forecast_mw": h.load_forecast_mw, "solar_mw": h.solar_mw, "wind_mw": h.wind_mw,
        "price_eur_mwh": h.price_eur_mwh, "solar_wind_mw": h.solar_wind_mw,
        "residual_load_mw": h.load_mw - h.solar_wind_mw,
        "any_cleaning_flag": h.filter(like="flag_").any(axis=1),
    }).reset_index(drop=True)
    for c in ["load_mw", "load_forecast_mw", "solar_mw", "wind_mw", "solar_wind_mw", "residual_load_mw", "price_eur_mwh"]:
        hourly[c] = hourly[c].astype("float32")
    hourly.to_parquet(OUT / "hourly.parquet", index=False)

    n = hourly.groupby("date_local").size()
    complete = n.index[1:-1]                          # first and last local day are partial
    daily = hourly.groupby("date_local").agg(
        avg_load_mw=("load_mw", "mean"), peak_load_mw=("load_mw", "max"), min_load_mw=("load_mw", "min"),
        solar_gwh=("solar_mw", lambda x: x.sum() / 1000), wind_gwh=("wind_mw", lambda x: x.sum() / 1000),
        load_gwh=("load_mw", lambda x: x.sum() / 1000), avg_price_eur_mwh=("price_eur_mwh", "mean"),
        is_weekend=("is_weekend", "first"), hours=("load_mw", "size")).reset_index()
    daily["is_complete_day"] = daily.date_local.isin(complete)
    daily.to_parquet(OUT / "daily.parquet", index=False)

    bt = pd.read_parquet("data/processed/forecasts_backtest.parquet")
    bt = bt[bt.fold.isin(["test_2019", "test_2020"])]
    fc = bt[["fold", "load_mw"] + [f"pred_{m}" for m in FORECAST_MODELS]].copy()
    fc.columns = [c.replace("pred_", "") for c in fc.columns]
    fc.insert(0, "timestamp_local", bt.index.tz_convert("Europe/Berlin").tz_localize(None))
    fc.reset_index(drop=True).to_parquet(OUT / "forecasts.parquet", index=False)
    pd.read_csv("docs/forecast_results.csv").to_parquet(OUT / "forecast_metrics.parquet", index=False)

    s = pd.read_parquet("data/processed/anomaly_scores.parquet")
    sc = pd.DataFrame({"timestamp_local": s.index.tz_convert("Europe/Berlin").tz_localize(None),
                       "load_mw": s.load_mw.astype("float32"), "expected_load_mw": s.expected_load_mw.astype("float32"),
                       "robust_z": s.robust_z.astype("float32"), "is_anomaly": s.is_anomaly}).reset_index(drop=True)
    sc.to_parquet(OUT / "anomaly_scores.parquet", index=False)
    ev = pd.read_parquet("data/processed/anomaly_events.parquet").drop(columns=["start_utc", "end_utc"])
    ev["start_local"] = ev.start_local.dt.tz_localize(None)
    ev["end_local"] = ev.end_local.dt.tz_localize(None)
    ev.to_parquet(OUT / "anomaly_events.parquet", index=False)
    pd.read_csv("docs/anomaly_injection_test.csv").to_parquet(OUT / "anomaly_injection.parquet", index=False)
    pd.read_csv("docs/kpis_by_year.csv").to_parquet(OUT / "kpis_by_year.parquet", index=False)

    manifest = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Open Power System Data, time series 2020-10-06 (hourly); original source ENTSO-E Transparency Platform",
        "source_url": "https://data.open-power-system-data.org/time_series/2020-10-06",
        "raw_sha256": hashlib.sha256(RAW.read_bytes()).hexdigest() if RAW.exists() else None,
        "scope": "Germany national load, wind, solar; day-ahead price for DE-LU (from 2018-09-30)",
        "coverage_utc": [str(h.index.min()), str(h.index.max())],
        "license_status": ("Re-used under the ENTSO-E Transparency Platform terms (June 2015 version reviewed): "
                           "source attribution to ENTSO-E required, no endorsement implied. OPSD citation given. "
                           "See docs/dataset_documentation.md."),
        "rows": {p.stem: len(pd.read_parquet(p)) for p in sorted(OUT.glob("*.parquet"))},
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.iterdir()) / 1e6
    print(json.dumps(manifest["rows"], indent=1), f"\ntotal size: {size:.1f} MB")


if __name__ == "__main__":
    main()
