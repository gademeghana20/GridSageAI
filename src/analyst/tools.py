"""Read-only, fixed data tools for the GridSage AI Energy Analyst.

These are the "approved queries": the language model can only call these functions with validated arguments.
It never writes SQL or code. Every tool reads the file snapshot in data/app (same numbers as the SQL database)
and returns small, rounded, JSON-serialisable results.
"""
from __future__ import annotations

import json
import os
from datetime import date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("GRIDSAGE_DATA_DIR", ROOT / "data" / "app"))
FIRST_DAY, LAST_DAY = date(2015, 1, 1), date(2020, 9, 30)
MODEL_NAMES = {"gradient_boosting": "GridSage gradient boosting", "entsoe_day_ahead": "ENTSO-E official day-ahead forecast",
               "hybrid_entsoe_plus_gb": "Hybrid (ENTSO-E + correction)", "ridge": "Linear (ridge)",
               "seasonal_naive_168h": "Same hour last week", "ma_same_hour_4w": "Average same hour, last 4 weeks",
               "naive_48h": "Same hour 2 days ago"}


class ToolError(ValueError):
    """Raised for invalid arguments; returned to the model as an error result."""


@lru_cache(maxsize=None)
def _t(name: str) -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / f"{name}.parquet")


def _r(x, nd=1):
    if x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x):
        return None
    return round(float(x), nd)


def _date(s: str, field: str) -> date:
    try:
        d = date.fromisoformat(s)
    except (TypeError, ValueError):
        raise ToolError(f"{field} must be a date in YYYY-MM-DD format, got {s!r}")
    if not FIRST_DAY <= d <= LAST_DAY:
        raise ToolError(f"{field}={d} is outside the data coverage {FIRST_DAY} to {LAST_DAY} (local dates, Germany).")
    return d


def _range(start: str, end: str):
    a, b = _date(start, "start_date"), _date(end, "end_date")
    if b < a:
        raise ToolError("end_date is before start_date")
    return pd.Timestamp(a), pd.Timestamp(b)


def _events_in(a: pd.Timestamp, b: pd.Timestamp) -> pd.DataFrame:
    ev = _t("anomaly_events")
    return ev[(ev.start_local.dt.normalize() <= b) & (ev.end_local.dt.normalize() >= a)]


def _event_rows(ev: pd.DataFrame) -> list[dict]:
    return [{"start_local": r.start_local.strftime("%Y-%m-%d %H:%M"), "method": r.method, "type": r.direction,
             "hours": int(r.n_hours), "vs_expected_pct": _r(r.mean_residual_pct), "strength_z": _r(r.max_abs_z),
             "detail": r.detail, "known_calendar_context": r.known_context or "none found"} for r in ev.itertuples()]


# ---------------------------------------------------------------- tools
def dataset_info() -> dict:
    m = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    return {
        "source": m.get("source"), "coverage_local_dates": [str(FIRST_DAY), str(LAST_DAY)],
        "scope": m.get("scope"), "license_status": m.get("license_status"),
        "attribution": "Data: ENTSO-E Transparency Platform, via Open Power System Data (2020), Time series v2020-10-06, "
                       "https://doi.org/10.25832/time_series/2020-10-06. Not endorsed by ENTSO-E or OPSD.",
        "units": "load/wind/solar in MW per hour (GW = MW/1000); energy in GWh/TWh; price in EUR/MWh",
        "limitations": [
            "Historical data only (2015-01-01 to 2020-09-30); not live.",
            "Germany national totals only; no regional, sector or household breakdown.",
            "'Wind+solar share of load' excludes hydro, biomass and other renewables.",
            "Day-ahead prices exist only from 2018-09-30 (DE-LU bidding zone).",
            "No weather data; regional and school holidays are not modelled.",
            "Forecast results are back-tests on history, not live forecasts.",
            "Relationships are associations; the data cannot prove causes.",
        ],
    }


def day_summary(day: str) -> dict:
    d = pd.Timestamp(_date(day, "day"))
    row = _t("daily").set_index("date_local").loc[d]
    sc = _t("anomaly_scores")
    s = sc[sc.timestamp_local.dt.normalize() == d]
    exp_sum = s.expected_load_mw.sum(min_count=1)
    h = _t("hourly")
    hd = h[h.date_local == d]
    return {
        "date": str(d.date()), "weekday": d.day_name(), "hours_in_data": int(row.hours),
        "complete_day": bool(row.is_complete_day),
        "avg_load_gw": _r(row.avg_load_mw / 1000, 2), "peak_load_gw": _r(row.peak_load_mw / 1000, 2),
        "peak_hour_local": int(hd.loc[hd.load_mw.idxmax(), "hour_local"]) if hd.load_mw.notna().any() else None,
        "min_load_gw": _r(row.min_load_mw / 1000, 2), "load_gwh": _r(row.load_gwh, 0),
        "wind_gwh": _r(row.wind_gwh, 0), "solar_gwh": _r(row.solar_gwh, 0),
        "wind_solar_share_of_load_pct": _r((hd.solar_wind_mw.sum() / hd.load_mw.sum()) * 100) if hd.solar_wind_mw.notna().all() else None,
        "avg_price_eur_mwh": _r(row.avg_price_eur_mwh, 2), "negative_price_hours": int((hd.price_eur_mwh < 0).sum()),
        "expected_load_gwh_by_model": _r(exp_sum / 1000, 0),
        "actual_vs_expected_pct": _r((hd.load_mw.sum() / exp_sum - 1) * 100) if pd.notna(exp_sum) else None,
        "anomaly_events": _event_rows(_events_in(d, d)),
        "note": "Expected load comes from a model using calendar (national holidays only) and past demand; "
                "known_calendar_context is context, not proof of cause.",
    }


def period_summary(start_date: str, end_date: str) -> dict:
    a, b = _range(start_date, end_date)
    dl = _t("daily")
    dd = dl[(dl.date_local >= a) & (dl.date_local <= b)]
    cd = dd[dd.is_complete_day]
    h = _t("hourly")
    hh = h[(h.date_local >= a) & (h.date_local <= b)]
    both = hh.dropna(subset=["solar_wind_mw", "load_mw"])
    pr = hh.price_eur_mwh.dropna()
    peak_i = hh.load_mw.idxmax()
    ev = _events_in(a, b)
    return {
        "start_date": str(a.date()), "end_date": str(b.date()), "days": len(dd), "complete_days": len(cd),
        "avg_load_gw": _r(hh.load_mw.mean() / 1000, 2),
        "peak_load_gw": _r(hh.load_mw.max() / 1000, 2),
        "peak_time_local": hh.loc[peak_i, "timestamp_local"].strftime("%Y-%m-%d %H:%M"),
        "min_load_gw": _r(hh.load_mw.min() / 1000, 2),
        "total_consumption_twh": _r(hh.load_mw.sum() / 1e6, 2),
        "weekday_avg_load_gw": _r(cd[~cd.is_weekend].avg_load_mw.mean() / 1000, 2),
        "weekend_avg_load_gw": _r(cd[cd.is_weekend].avg_load_mw.mean() / 1000, 2),
        "wind_solar_share_of_load_pct": _r(both.solar_wind_mw.sum() / both.load_mw.sum() * 100),
        "wind_twh": _r(hh.wind_mw.sum() / 1e6, 2), "solar_twh": _r(hh.solar_mw.sum() / 1e6, 2),
        "priced_hours": int(len(pr)), "avg_price_eur_mwh": _r(pr.mean(), 2) if len(pr) else None,
        "negative_price_hours": int((pr < 0).sum()),
        "anomaly_events_by_method": ev.method.value_counts().to_dict(),
        "notes": [n for n in ["Prices exist only from 2018-09-30." if a < pd.Timestamp("2018-09-30") else None,
                              "Period includes partial boundary days." if len(cd) < len(dd) else None] if n],
    }


def compare_periods(a_start: str, a_end: str, b_start: str, b_end: str) -> dict:
    pa, pb = period_summary(a_start, a_end), period_summary(b_start, b_end)
    keys = ["avg_load_gw", "peak_load_gw", "weekday_avg_load_gw", "weekend_avg_load_gw",
            "wind_solar_share_of_load_pct", "avg_price_eur_mwh"]
    diff = {}
    for k in keys:
        x, y = pa.get(k), pb.get(k)
        if x is not None and y is not None and y != 0:
            diff[k] = {"a": x, "b": y, "a_vs_b_pct": _r((x / y - 1) * 100), "a_minus_b": _r(x - y, 2)}
    return {"period_a": pa, "period_b": pb, "differences_a_vs_b": diff,
            "note": "Shares are compared as percentage-point differences (a_minus_b), levels as % changes."}


def hourly_profile(start_date: str, end_date: str) -> dict:
    a, b = _range(start_date, end_date)
    h = _t("hourly")
    hh = h[(h.date_local >= a) & (h.date_local <= b)]
    g = hh.groupby(["is_weekend", "hour_local"]).agg(load=("load_mw", "mean"), solar=("solar_mw", "mean"),
                                                     wind=("wind_mw", "mean"))
    out = {}
    for wk, label in [(False, "weekday"), (True, "weekend")]:
        if wk in g.index.get_level_values(0):
            x = g.loc[wk]
            out[label] = {"avg_load_gw_by_hour": [_r(v / 1000, 1) for v in x.load],
                          "avg_solar_gw_by_hour": [_r(v / 1000, 1) for v in x.solar],
                          "peak_hour": int(x.load.idxmax()), "lowest_hour": int(x.load.idxmin())}
    return {"start_date": str(a.date()), "end_date": str(b.date()), "hours_are_local_0_to_23": True, **out}


def yearly_kpis(year: int | None = None) -> dict:
    k = _t("kpis_by_year").copy()
    if year is not None:
        if year not in set(k.year):
            raise ToolError(f"year must be one of {sorted(k.year)}")
        k = k[k.year == year]
    rows = []
    for r in k.itertuples():
        rows.append({"year": int(r.year), "avg_load_gw": _r(r.avg_load_gw, 2), "peak_load_gw": _r(r.peak_load_gw, 2),
                     "total_consumption_twh": _r(r.total_twh, 1), "load_factor": _r(r.load_factor, 3),
                     "wind_solar_share_of_load_pct": _r(r.wind_solar_share_pct, 1),
                     "min_residual_load_gw": _r(r.min_residual_gw, 2),
                     "negative_price_hours": None if pd.isna(r.negative_price_hours) else int(r.negative_price_hours),
                     "entsoe_forecast_mape_pct": _r(r.entsoe_mape_pct, 2), "hours": int(r.hours)})
    return {"years": rows, "notes": ["2020 covers January-September only (totals not comparable).",
                                     "2015 lacks its first local hour.",
                                     "Total consumption and negative-price hours are given only for (nearly) full years."]}


def forecast_accuracy(test_period: str, month: int | None = None) -> dict:
    if test_period not in ("validation", "test_2019", "test_2020"):
        raise ToolError("test_period must be validation (2018), test_2019 or test_2020")
    if month is None:
        m = _t("forecast_metrics")
        m = m[m.fold == test_period].sort_values("mape_pct")
        return {"test_period": test_period,
                "models": [{"model": MODEL_NAMES.get(r.model, r.model), "mape_pct": _r(r.mape_pct, 2),
                            "mae_mw": _r(r.mae_mw, 0), "bias_mw": _r(r.bias_mw, 0),
                            "mape_holidays_pct": _r(r.mape_holidays_pct, 2), "mape_non_holidays_pct": _r(r.mape_non_holidays_pct, 2)}
                           for r in m.itertuples()],
                "context": ["All models scored on identical hours; information rule: only load data up to end of day D-2.",
                            "ENTSO-E's 2019 forecast was biased low by about 1.3 GW on average, which explains much of the 2019 gap.",
                            "Back-test on history; no weather data used by GridSage models."]}
    if test_period == "validation":
        raise ToolError("monthly detail is available for test_2019 and test_2020 only")
    if not 1 <= month <= 12:
        raise ToolError("month must be 1-12")
    f = _t("forecasts")
    f = f[(f.fold == test_period) & (f.timestamp_local.dt.month == month)]
    if f.empty:
        raise ToolError("no data for that month in this test period (2020 ends in September)")
    models = ["gradient_boosting", "entsoe_day_ahead", "hybrid_entsoe_plus_gb", "seasonal_naive_168h", "ridge"]
    f = f.dropna(subset=["load_mw"] + models)
    return {"test_period": test_period, "month": month, "hours": len(f),
            "models": sorted([{"model": MODEL_NAMES[c], "mape_pct": _r(((f[c] - f.load_mw).abs() / f.load_mw).mean() * 100, 2),
                               "bias_mw": _r((f[c] - f.load_mw).mean(), 0)} for c in models], key=lambda x: x["mape_pct"])}


def list_anomalies(start_date: str, end_date: str, method: str | None = None, only_unexplained: bool = False) -> dict:
    a, b = _range(start_date, end_date)
    ev = _events_in(a, b)
    if method is not None:
        if method not in ("demand_residual", "daily_residual", "daily_shape", "data_quality"):
            raise ToolError("method must be demand_residual, daily_residual, daily_shape or data_quality")
        ev = ev[ev.method == method]
    if only_unexplained:
        ev = ev[ev.known_context == ""]
    total = len(ev)
    ev = ev.sort_values(["max_abs_z", "start_local"], ascending=[False, True]).head(25)
    return {"start_date": str(a.date()), "end_date": str(b.date()), "total_events": total,
            "events_shown": len(ev), "events": _event_rows(ev.sort_values("start_local")),
            "method_meanings": {"demand_residual": "hours far from expected load (robust z >= 4)",
                                "daily_residual": "whole day far from expected (z >= 3.5)",
                                "daily_shape": "unusual 24-hour load curve (IsolationForest)",
                                "data_quality": "stuck values or implausible hour-to-hour jumps"},
            "note": "Strength (z) is comparable only within one method. Context is not proof of cause."}


TOP_METRICS = {"peak_load": ("peak_load_mw", 1000, "GW"), "avg_load": ("avg_load_mw", 1000, "GW"),
               "min_load": ("min_load_mw", 1000, "GW"), "wind_energy": ("wind_gwh", 1, "GWh"),
               "solar_energy": ("solar_gwh", 1, "GWh"), "avg_price": ("avg_price_eur_mwh", 1, "EUR/MWh")}


def top_days(metric: str, order: str = "highest", year: int | None = None, n: int = 5) -> dict:
    if metric not in TOP_METRICS:
        raise ToolError(f"metric must be one of {list(TOP_METRICS)}")
    if order not in ("highest", "lowest"):
        raise ToolError("order must be highest or lowest")
    if not 1 <= n <= 10:
        raise ToolError("n must be 1-10")
    col, div, unit = TOP_METRICS[metric]
    d = _t("daily")
    d = d[d.is_complete_day].dropna(subset=[col])
    if year is not None:
        d = d[d.date_local.dt.year == year]
        if d.empty:
            raise ToolError("no complete days with that metric in that year")
    d = d.sort_values(col, ascending=(order == "lowest")).head(n)
    return {"metric": metric, "unit": unit, "order": order, "year": year,
            "days": [{"date": str(r.date_local.date()), "weekday": r.date_local.day_name(),
                      "value": _r(getattr(r, col) / div, 2)} for r in d.itertuples()],
            "note": "Complete local days only." + (" Prices exist only from 2018-09-30." if metric == "avg_price" else "")}


# ---------------------------------------------------------------- registry (schemas for the model)
def _s(props: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


DATE = {"type": "string", "description": "Local date YYYY-MM-DD between 2015-01-01 and 2020-09-30"}
TOOLS = {
    "dataset_info": (dataset_info, "Describe the dataset: source, coverage, units, licence status and limitations.", _s({}, [])),
    "day_summary": (day_summary, "Everything about one local day: load (avg/peak/min), wind and solar energy, price, "
                    "actual vs model-expected load, and any anomaly events with calendar context.",
                    _s({"day": DATE}, ["day"])),
    "period_summary": (period_summary, "Aggregate statistics for a date range: average/peak/min load, total consumption, "
                       "weekday vs weekend averages, wind+solar share, wind/solar energy, price, negative-price hours, anomaly counts.",
                       _s({"start_date": DATE, "end_date": DATE}, ["start_date", "end_date"])),
    "compare_periods": (compare_periods, "Compare two date ranges (A vs B), e.g. a month against the same month a year earlier.",
                        _s({"a_start": DATE, "a_end": DATE, "b_start": DATE, "b_end": DATE},
                           ["a_start", "a_end", "b_start", "b_end"])),
    "hourly_profile": (hourly_profile, "Average load and solar by local hour (0-23), weekday vs weekend, for a date range.",
                       _s({"start_date": DATE, "end_date": DATE}, ["start_date", "end_date"])),
    "yearly_kpis": (yearly_kpis, "Yearly KPIs: average/peak load, total consumption, load factor, wind+solar share, "
                    "minimum residual load, negative-price hours, ENTSO-E forecast error. year=null returns all years.",
                    _s({"year": {"anyOf": [{"type": "integer"}, {"type": "null"}], "description": "2015-2020, or null for all years"}}, ["year"])),
    "forecast_accuracy": (forecast_accuracy, "Day-ahead load forecast back-test accuracy by model (MAPE, MAE, bias) for "
                          "validation (2018), test_2019 or test_2020; optional month (1-12) for monthly detail (test periods only).",
                          _s({"test_period": {"type": "string", "enum": ["validation", "test_2019", "test_2020"]},
                              "month": {"anyOf": [{"type": "integer"}, {"type": "null"}], "description": "1-12 or null"}},
                             ["test_period", "month"])),
    "list_anomalies": (list_anomalies, "Detected anomaly events in a date range (strongest 25 shown), optionally one method "
                       "or only events without known calendar context.",
                       _s({"start_date": DATE, "end_date": DATE,
                           "method": {"anyOf": [{"type": "string", "enum": ["demand_residual", "daily_residual", "daily_shape", "data_quality"]},
                                                {"type": "null"}], "description": "one method, or null for all"},
                           "only_unexplained": {"type": "boolean"}},
                          ["start_date", "end_date", "method", "only_unexplained"])),
    "top_days": (top_days, "Rank complete days by a metric (peak_load, avg_load, min_load, wind_energy, solar_energy, avg_price), "
                 "highest or lowest, optionally within one year.",
                 _s({"metric": {"type": "string", "enum": list(TOP_METRICS)},
                     "order": {"type": "string", "enum": ["highest", "lowest"]},
                     "year": {"anyOf": [{"type": "integer"}, {"type": "null"}], "description": "2015-2020 or null for all years"},
                     "n": {"type": "integer", "description": "number of days, 1-10"}},
                    ["metric", "order", "year", "n"])),
}


def tool_definitions() -> list[dict]:
    """Tool list for the Messages API, in a fixed order (stable prefix for prompt caching)."""
    return [{"name": n, "description": d, "input_schema": s, "strict": True} for n, (_, d, s) in TOOLS.items()]


def run_tool(name: str, args: dict) -> dict:
    if name not in TOOLS:
        raise ToolError(f"unknown tool {name!r}")
    fn = TOOLS[name][0]
    try:
        return fn(**(args or {}))
    except TypeError as e:  # wrong / missing argument names
        raise ToolError(f"invalid arguments for {name}: {e}")
