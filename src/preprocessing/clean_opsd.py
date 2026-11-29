"""Clean the OPSD hourly time series for Germany.

Input : data/raw/opsd/time_series_60min_singleindex.csv  (never modified)
Output: data/processed/de_hourly.parquet  and  data/processed/de_cleaning_log.json

Rules (see docs/cleaning_methodology.md):
 1. Keep only the German national columns + DE-LU day-ahead price.
 2. Drop the leading row that precedes ENTSO-E coverage (2014-12-31 23:00 UTC, all empty).
 3. Solar > 50 MW during local dark hours (22:00-03:59 Europe/Berlin) is physically implausible
    -> set to NaN and flagged. Smaller night values (<= 50 MW) are kept as published.
 4. Missing values: linear (time) interpolation ONLY for gaps of <= 3 consecutive hours
    (masked solar values are never interpolated).
    Longer gaps stay NaN (never invent a daily cycle). Every filled value is flagged.
 5. Nothing else is altered: no outlier removal, no rescaling, no price filtering (negative prices are real).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("data/raw/opsd/time_series_60min_singleindex.csv")
OUT = Path("data/processed")
MAX_GAP_H = 3
NIGHT_SOLAR_LIMIT_MW = 50
LOCAL_DARK_HOURS = [22, 23, 0, 1, 2, 3]

COLS = {
    "DE_load_actual_entsoe_transparency": "load_mw",
    "DE_load_forecast_entsoe_transparency": "load_forecast_mw",
    "DE_solar_generation_actual": "solar_mw",
    "DE_wind_generation_actual": "wind_mw",
    "DE_wind_onshore_generation_actual": "wind_onshore_mw",
    "DE_wind_offshore_generation_actual": "wind_offshore_mw",
    "DE_LU_price_day_ahead": "price_eur_mwh",
}
FILLABLE = ["solar_mw", "wind_mw", "wind_onshore_mw", "wind_offshore_mw"]  # price/load/forecast are never filled


def fill_short_gaps(s: pd.Series, max_len: int) -> tuple[pd.Series, pd.Series]:
    """Interpolate only runs of NaN with length <= max_len that are bounded by valid values."""
    na = s.isna()
    run_id = (na != na.shift()).cumsum()
    run_len = na.groupby(run_id).transform("sum")
    first_valid, last_valid = s.first_valid_index(), s.last_valid_index()
    inside = (s.index > first_valid) & (s.index < last_valid)
    fillable = na & (run_len <= max_len) & inside
    interp = s.interpolate(method="time")
    out = s.where(~fillable, interp)
    return out, fillable


def main() -> None:
    raw = pd.read_csv(RAW, parse_dates=["utc_timestamp"]).set_index("utc_timestamp")
    log = {"raw_rows": int(len(raw)), "raw_cols": int(raw.shape[1])}

    df = raw[list(COLS)].rename(columns=COLS)
    empty_lead = df.index[df.isna().all(axis=1)]
    log["dropped_all_empty_rows"] = [str(t) for t in empty_lead]
    df = df.drop(index=empty_lead)
    log["rows_after_drop"] = int(len(df))

    assert df.index.is_unique and df.index.is_monotonic_increasing
    assert (df.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all(), "non-hourly step"

    local = df.index.tz_convert("Europe/Berlin")
    dark = pd.Series(local.hour, index=df.index).isin(LOCAL_DARK_HOURS)
    bad_solar = dark & (df["solar_mw"] > NIGHT_SOLAR_LIMIT_MW)
    log["solar_masked_night_values"] = {str(t): float(v) for t, v in df.loc[bad_solar, "solar_mw"].items()}
    df["flag_solar_masked"] = bad_solar
    df.loc[bad_solar, "solar_mw"] = np.nan

    log["missing_before_fill"] = {c: int(df[c].isna().sum()) for c in COLS.values()}
    for c in FILLABLE:
        filled_series, filled = fill_short_gaps(df[c], MAX_GAP_H)
        if c == "solar_mw":  # masked (implausible) values stay empty; never interpolate them
            filled = filled & ~df["flag_solar_masked"]
            filled_series = df[c].where(~filled, filled_series)
        df[c], df[f"flag_filled_{c}"] = filled_series, filled
    log["values_filled"] = {c: int(df[f"flag_filled_{c}"].sum()) for c in FILLABLE}
    log["missing_after_fill"] = {c: int(df[c].isna().sum()) for c in COLS.values()}

    # derived fields
    df["solar_wind_mw"] = df["solar_mw"] + df["wind_mw"]  # NaN if either is missing
    df["solar_wind_pct_of_load"] = 100 * df["solar_wind_mw"] / df["load_mw"]
    loc = df.index.tz_convert("Europe/Berlin")
    df["timestamp_local"] = loc
    df["year"], df["month"], df["hour_local"] = loc.year, loc.month, loc.hour
    df["day_of_week"] = loc.day_of_week  # 0 = Monday
    df["is_weekend"] = df["day_of_week"] >= 5
    df.index.name = "timestamp_utc"

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "de_hourly.parquet")
    log["final_rows"] = int(len(df))
    log["final_range_utc"] = [str(df.index.min()), str(df.index.max())]
    (OUT / "de_cleaning_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
