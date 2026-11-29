"""Export compact JSON for the React website (web/public/data) from the verified pipeline outputs.

Run from the repo root after the pipeline:  python src/app_data/export_web_json.py
Hourly series are stored as arrays with a UTC start time and a 1-hour step (the UTC index is continuous),
so the browser converts to Europe/Berlin local time itself. Values are rounded to whole MW / 0.1 GW / 0.01 %.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

APP = Path("data/app")
PROC = Path("data/processed")
OUT = Path("web/public/data")


def r(x, nd=2):
    return None if x is None or pd.isna(x) else round(float(x), nd)


def ints(s):
    return [None if pd.isna(v) else int(round(float(v))) for v in s]


def dump(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{name}.json"
    p.write_text(json.dumps(obj, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return p.stat().st_size


def _rho(h):
    """Spearman rank correlation of day-ahead price with load and residual load (hours where all three exist)."""
    pr = h.dropna(subset=["price_eur_mwh", "residual_load_mw", "load_mw"])
    rk = pr[["price_eur_mwh", "load_mw", "residual_load_mw"]].rank()
    return {"rhoLoad": r(rk.price_eur_mwh.corr(rk.load_mw), 2), "rhoResidual": r(rk.price_eur_mwh.corr(rk.residual_load_mw), 2)}


def main():
    h = pd.read_parquet(APP / "hourly.parquet")
    d = pd.read_parquet(APP / "daily.parquet")
    k = pd.read_parquet(APP / "kpis_by_year.parquet")
    fm = pd.read_parquet(APP / "forecast_metrics.parquet")
    man = json.loads((APP / "manifest.json").read_text(encoding="utf-8"))
    sizes = {}

    # ---------------- overview
    cd = d[d.is_complete_day].copy()
    cd["avg_gw"] = cd.avg_load_mw / 1000
    cd["d7"] = cd.avg_gw.rolling(7, center=True).mean()
    cd["d28"] = cd.avg_gw.rolling(28, center=True).mean()
    we = cd.assign(y=cd.date_local.dt.year).groupby(["y", "is_weekend"]).avg_load_mw.mean().unstack()
    m19 = fm[fm.fold == "test_2019"].set_index("model").mape_pct
    sc = pd.read_parquet(APP / "anomaly_scores.parquet")
    ev = pd.read_parquet(APP / "anomaly_events.parquet")
    dem = ev[ev.method.isin(["demand_residual", "daily_residual"])]
    headline = {"oursMape2019": r(m19["gradient_boosting"]), "entsoeMape2019": r(m19["entsoe_day_ahead"]),
                "flaggedHours": int(sc.is_anomaly.sum()), "flaggedShare": r(sc.is_anomaly[sc.robust_z.notna()].mean() * 100, 2),
                "events": int(len(ev)), "demandEventsExplainedPct": r(dem.known_context.ne("").mean() * 100, 0),
                "hours": int(len(h)), "days": int(len(cd)),
                **_rho(h)}
    # energy mix per local year over hours where load, wind and solar all exist (same basis as wind+solar share)
    both = h.dropna(subset=["load_mw", "wind_mw", "solar_mw"])
    mix = [{"year": int(y), "loadTwh": r(g.load_mw.sum() / 1e6, 2), "windTwh": r(g.wind_mw.sum() / 1e6, 2),
            "solarTwh": r(g.solar_mw.sum() / 1e6, 2), "hours": int(len(g))} for y, g in both.groupby("year")]
    sizes["overview"] = dump("overview", {
        "headline": headline,
        "mix": mix,
        "kpis": [{"year": int(x.year), "avgLoadGw": r(x.avg_load_gw, 3), "peakLoadGw": r(x.peak_load_gw, 3),
                  "totalTwh": r(x.total_twh, 2), "loadFactor": r(x.load_factor, 3),
                  "windSolarPct": r(x.wind_solar_share_pct, 1), "minResidualGw": r(x.min_residual_gw),
                  "negativePriceHours": None if pd.isna(x.negative_price_hours) else int(x.negative_price_hours),
                  "entsoeMapePct": r(x.entsoe_mape_pct), "hours": int(x.hours)} for x in k.itertuples()],
        "weekendEffect": [{"year": int(y), "pct": r((row[True] / row[False] - 1) * 100, 1)} for y, row in we.iterrows()],
        "daily": {"date": cd.date_local.dt.strftime("%Y-%m-%d").tolist(),
                  "avg": [r(v, 2) for v in cd.avg_gw], "d7": [r(v, 2) for v in cd.d7], "d28": [r(v, 2) for v in cd.d28],
                  "peak": [r(v / 1000, 2) for v in cd.peak_load_mw],
                  "wind": [r(v, 0) for v in cd.wind_gwh], "solar": [r(v, 0) for v in cd.solar_gwh]},
    })

    # ---------------- patterns (sums + counts so the browser can combine any year range exactly)
    prof = h.groupby(["year", "is_weekend", "hour_local"]).load_mw.agg(["sum", "count"]).reset_index()
    dow = cd.assign(y=cd.date_local.dt.year, dow=cd.date_local.dt.day_of_week).groupby(["y", "dow"]).avg_load_mw.agg(["sum", "count"]).reset_index()
    heat = h.groupby(["year", "month", "hour_local"]).load_mw.agg(["sum", "count"]).reset_index()
    pr = h.dropna(subset=["price_eur_mwh", "residual_load_mw", "load_mw"])
    rk = pr[["price_eur_mwh", "load_mw", "residual_load_mw"]].rank()
    smp = pr.sample(2500, random_state=1).sort_values("timestamp_utc")
    sizes["patterns"] = dump("patterns", {
        "years": sorted(int(y) for y in h.year.unique()),
        "profile": [[int(a), int(b), int(c), r(s, 0), int(n)] for a, b, c, s, n in prof.itertuples(index=False)],
        "weekday": [[int(a), int(b), r(s, 0), int(n)] for a, b, s, n in dow.itertuples(index=False)],
        "heatmap": [[int(a), int(b), int(c), r(s, 0), int(n)] for a, b, c, s, n in heat.itertuples(index=False)],
        "price": {"period": [str(pr.timestamp_utc.min().date()), str(pr.timestamp_utc.max().date())],
                  "hours": int(len(pr)),
                  "rhoLoad": r(rk.price_eur_mwh.corr(rk.load_mw), 2), "rhoResidual": r(rk.price_eur_mwh.corr(rk.residual_load_mw), 2),
                  "sample": [[r(a / 1000, 2), r(b / 1000, 2), r(c, 1)] for a, b, c in
                             zip(smp.load_mw, smp.residual_load_mw, smp.price_eur_mwh)]},
    })

    # ---------------- forecasting
    bt = pd.read_parquet(PROC / "forecasts_backtest.parquet")
    models = ["gradient_boosting", "entsoe_day_ahead", "hybrid_entsoe_plus_gb", "seasonal_naive_168h", "ridge"]
    folds = {}
    for fold in ["test_2019", "test_2020"]:
        b = bt[bt.fold == fold]
        idx = b.index.tz_convert("UTC")
        assert (idx.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()
        ok = b.dropna(subset=["load_mw", "pred_gradient_boosting", "pred_entsoe_day_ahead"])
        mon = ok.groupby(ok.index.tz_convert("Europe/Berlin").strftime("%Y-%m")).apply(
            lambda x: pd.Series({m: (x[f"pred_{m}"] - x.load_mw).abs().div(x.load_mw).mean() * 100 for m in ["gradient_boosting", "entsoe_day_ahead"]}))
        folds[fold] = {"startUtc": idx[0].strftime("%Y-%m-%dT%H:%MZ"), "actual": ints(b.load_mw),
                       **{m: ints(b[f"pred_{m}"]) for m in models},
                       "monthly": [{"month": mth, "ours": r(v.gradient_boosting), "entsoe": r(v.entsoe_day_ahead)} for mth, v in mon.iterrows()]}
    sizes["forecasting"] = dump("forecasting", {
        "metrics": [{"fold": x.fold, "model": x.model, "hours": int(x.n_hours), "mape": r(x.mape_pct), "mae": r(x.mae_mw, 0),
                     "rmse": r(x.rmse_mw, 0), "bias": r(x.bias_mw, 0), "mapeHolidays": r(x.mape_holidays_pct),
                     "mapeNormal": r(x.mape_non_holidays_pct)} for x in fm.itertuples()],
        "folds": folds})

    # ---------------- anomalies
    s = pd.read_parquet(PROC / "anomaly_scores.parquet")
    e = pd.read_parquet(PROC / "anomaly_events.parquet")
    inj = pd.read_csv("docs/anomaly_injection_test.csv")
    si = s.index.tz_convert("UTC")
    assert (si.to_series().diff().dropna() == pd.Timedelta(hours=1)).all()
    t0 = si[0]
    pos = lambda t: int((pd.Timestamp(t).tz_convert("UTC") - t0) / pd.Timedelta(hours=1))
    sizes["anomalies"] = dump("anomalies", {
        "startUtc": t0.strftime("%Y-%m-%dT%H:%MZ"),
        "actual": ints(s.load_mw), "expected": ints(s.expected_load_mw),
        "flagged": [i for i, f in enumerate(s.is_anomaly.values) if f],
        "scoredHours": int(s.robust_z.notna().sum()),
        "events": [{"id": int(x.event_id), "method": x.method, "series": x.series, "type": x.direction,
                    "start": pos(x.start_utc), "end": pos(x.end_utc), "hours": int(x.n_hours),
                    "pct": r(x.mean_residual_pct, 1), "z": r(x.max_abs_z, 1), "detail": x.detail,
                    "context": x.known_context} for x in e.itertuples()],
        "injection": [{"threshold": float(x.threshold_z), "size": int(x.size_pct), "direction": x.direction,
                       "recall": r(x.recall, 3), "flagShare": r(x.share_of_all_hours_flagged, 4)} for x in inj.itertuples()],
    })

    sizes["meta"] = dump("meta", {**{k_: man[k_] for k_ in ["source", "source_url", "scope", "coverage_utc", "license_status", "built_at_utc"]},
                                  "rows": man["rows"]})
    total = sum(sizes.values())
    print({k_: f"{v / 1024:.0f} KB" for k_, v in sizes.items()}, f"total {total / 1024:.0f} KB")


if __name__ == "__main__":
    main()
