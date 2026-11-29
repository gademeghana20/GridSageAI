"""Anomaly detection for German hourly electricity data (after-the-fact analysis, not real-time).

Run from the repo root with the venv active:  python src/anomaly/detect.py
Methods
  A. demand_residual  - expected load from a gradient-boosting model cross-fitted leave-one-YEAR-out
                        (the model never sees the year it scores, so it cannot memorise that year's anomalies).
                        Hourly robust z = residual / (1.4826 * MAD of that year's residuals).
                        Hour anomaly: |z| >= Z_HOUR. Consecutive anomalous hours form one event.
  B. daily_residual   - daily mean residual as % of expected; robust z over all days; |z| >= Z_DAY.
  C. daily_shape      - IsolationForest on each complete 24-hour day's load shape (hourly load / daily mean)
                        plus its weekday; flags days whose curve looks unusual regardless of level.
  D. data_quality     - stuck values (same non-zero value >= STUCK_H hours) and unusual hour-to-hour ramps
                        (robust z of the change vs. typical change for that hour/weekday-type/month >= Z_RAMP).
Also runs an injection test: synthetic spikes/dips are added to actual load and the recall of method A is measured.
Outputs: data/processed/anomaly_scores.parquet (hourly), data/processed/anomaly_events.parquet,
         docs/anomaly_events.csv, docs/anomaly_injection_test.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "forecasting"))
from features import build_features  # noqa: E402

Z_HOUR, Z_DAY, Z_RAMP = 4.0, 3.5, 6.0
STUCK_H = 4
SHAPE_CONTAMINATION = 0.01  # IsolationForest: flag ~1% of days as unusual shapes
TREE = ["hour", "dow", "month", "is_holiday", "near_holiday", "xmas_period", "load_lag168_was_holiday",
        "load_lag_48", "load_lag_72", "load_lag_96", "load_lag_120", "load_lag_144", "load_lag_168", "load_lag_336",
        "load_mean_24h_to_lag48", "load_mean_same_hour_4w", "doy_sin", "doy_cos"]
HGB = dict(learning_rate=0.05, max_leaf_nodes=31, max_iter=600, random_state=0)  # settings chosen in Phase 5


def mad_scale(x):
    x = x.dropna()
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def expected_load(df):
    """Leave-one-year-out (local year) predictions of load."""
    out = pd.Series(np.nan, index=df.index)
    years = df.date_local.dt.year
    for y in sorted(years.unique()):
        tr, te = df[(years != y) & df.load_mw.notna()], df[years == y]
        m = HistGradientBoostingRegressor(**HGB).fit(tr[TREE], tr.load_mw)
        out[te.index] = m.predict(te[TREE])
    # warm-up: the first 4 weeks of data lack the 4-week history features, so no reliable expectation exists
    out[df.load_mean_same_hour_4w.isna()] = np.nan
    return out


REGIONAL_FIXED = {(1, 6): "Epiphany (regional holiday)", (8, 15): "Assumption Day (regional holiday)",
                  (10, 31): "Reformation Day (regional holiday)", (11, 1): "All Saints' Day (regional holiday)"}
COVID_START, COVID_END = pd.Timestamp("2020-03-16"), pd.Timestamp("2020-05-31")  # main German restriction period


def explain(day: pd.Timestamp, nat_hol: set, dst_days: set) -> str:
    """Known calendar context for a local date. Context is not proof of cause."""
    from dateutil.easter import easter
    notes, d = [], day.date()
    ea = easter(d.year)
    corpus = ea + pd.Timedelta(days=60).to_pytimedelta()

    def regional(x):
        return x == easter(x.year) + pd.Timedelta(days=60).to_pytimedelta() or (
            (x.month, x.day) in REGIONAL_FIXED and not (x.year == 2017 and x.month == 10))

    if d in nat_hol:
        notes.append("national public holiday")
    if d == corpus:
        notes.append("Corpus Christi (regional holiday)")
    if (d.month, d.day) in REGIONAL_FIXED and not (d.year == 2017 and d.month == 10):
        notes.append(REGIONAL_FIXED[(d.month, d.day)])
    if d in (ea - pd.Timedelta(days=1).to_pytimedelta(), ea):
        notes.append("Easter weekend")
    prev_, next_ = (day - pd.Timedelta(days=1)).date(), (day + pd.Timedelta(days=1)).date()
    if day.day_of_week in (0, 4) and (prev_ in nat_hol or next_ in nat_hol or regional(prev_) or regional(next_)):
        notes.append("bridge day next to a holiday")
    wk = (day - pd.Timedelta(days=7)).date()
    wk_ea = easter(wk.year)
    if wk in nat_hol or regional(wk) or wk in (wk_ea - pd.Timedelta(days=1).to_pytimedelta(), wk_ea):
        notes.append("one week after a holiday (model artefact: it uses last week's load as input)")
    if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 6):
        notes.append("Christmas-New Year period")
    if d in dst_days:
        notes.append("clock-change day")
    if COVID_START <= day <= COVID_END:
        notes.append("coincides with COVID-19 restrictions")
    return "; ".join(notes)


def runs_to_events(mask, key_index):
    """Group consecutive True values of a boolean Series (hourly index) into (start, end, n) tuples."""
    g = (mask != mask.shift()).cumsum()
    ev = []
    for _, block in mask[mask].groupby(g[mask]):
        ev.append((block.index.min(), block.index.max(), len(block)))
    return ev


def score_hours(df, expected):
    s = pd.DataFrame(index=df.index)
    s["load_mw"], s["expected_load_mw"] = df.load_mw, expected
    s["residual_mw"] = s.load_mw - s.expected_load_mw
    s["residual_pct"] = s.residual_mw / s.expected_load_mw * 100
    yr = df.date_local.dt.year
    scale = s.residual_mw.groupby(yr).transform(lambda x: mad_scale(x))
    s["robust_z"] = s.residual_mw / scale
    s["is_anomaly"] = s.robust_z.abs() >= Z_HOUR
    s["date_local"] = df.date_local
    return s


def demand_events(s):
    rows = []
    for start, end, n in runs_to_events(s.is_anomaly, s.index):
        b = s.loc[start:end]
        rows.append(dict(method="demand_residual", series="load_mw", start_utc=start, end_utc=end, n_hours=n,
                         direction="above_expected" if b.residual_mw.mean() > 0 else "below_expected",
                         max_abs_z=b.robust_z.abs().max(), mean_residual_mw=b.residual_mw.mean(),
                         mean_residual_pct=b.residual_pct.mean(),
                         detail=f"load {b.residual_pct.mean():+.1f}% vs expected over {n} h"))
    return rows


def daily_residual_events(s, complete_days):
    d = s[s.date_local.isin(complete_days)].groupby("date_local").agg(
        res=("residual_mw", "sum"), exp=("expected_load_mw", "sum"))
    d["pct"] = d.res / d.exp * 100
    d["z"] = (d.pct - d.pct.median()) / mad_scale(d.pct)
    rows = []
    for day, r in d[d.z.abs() >= Z_DAY].iterrows():
        idx = s.index[s.date_local == day]
        rows.append(dict(method="daily_residual", series="load_mw", start_utc=idx.min(), end_utc=idx.max(),
                         n_hours=len(idx), direction="above_expected" if r.pct > 0 else "below_expected",
                         max_abs_z=abs(r.z), mean_residual_mw=r.res / len(idx), mean_residual_pct=r.pct,
                         detail=f"daily load {r.pct:+.1f}% vs expected"))
    return rows, d


def daily_shape_events(h, df):
    loc = pd.DatetimeIndex(h.timestamp_local)
    t = pd.DataFrame({"day": df.date_local, "hour": loc.hour, "load": h.load_mw})
    piv = t.pivot_table(index="day", columns="hour", values="load", aggfunc="mean")
    n = t.groupby("day").size()
    piv = piv[(n == 24).reindex(piv.index).values].dropna()          # 24-hour days only (excludes DST days)
    shape = piv.div(piv.mean(axis=1), axis=0)
    X = shape.copy()
    X.columns = [f"h{c:02d}" for c in X.columns]
    X["weekend"] = (X.index.day_of_week >= 5).astype(float)
    iso = IsolationForest(n_estimators=300, contamination=SHAPE_CONTAMINATION, random_state=0).fit(X)
    score = -iso.score_samples(X)                                        # higher = more unusual
    flagged = X.index[iso.predict(X) == -1]
    rows = []
    for day in flagged:
        idx = h.index[df.date_local == day]
        rows.append(dict(method="daily_shape", series="load_mw", start_utc=idx.min(), end_utc=idx.max(), n_hours=len(idx),
                         direction="unusual_shape", max_abs_z=np.nan, mean_residual_mw=np.nan, mean_residual_pct=np.nan,
                         detail=f"unusual 24-h load shape (isolation score {score[X.index.get_loc(day)]:.3f})"))
    return rows, pd.Series(score, index=X.index, name="shape_score")


def data_quality_events(h, df):
    rows = []
    for c in ["load_mw", "load_forecast_mw", "solar_mw", "wind_mw", "wind_onshore_mw", "wind_offshore_mw"]:
        s = h[c]
        g = (s != s.shift()).cumsum()
        run = s.groupby(g).transform("size")
        stuck = (run >= STUCK_H) & s.notna() & (s > 0)
        for start, end, n in runs_to_events(stuck, h.index):
            rows.append(dict(method="data_quality", series=c, start_utc=start, end_utc=end, n_hours=n,
                             direction="stuck_value", max_abs_z=np.nan, mean_residual_mw=np.nan, mean_residual_pct=np.nan,
                             detail=f"{c} constant at {s[start]:.0f} MW for {n} h"))
    # unusual ramps in load: hour-to-hour change vs typical change for (hour, weekend, month, summer/winter time).
    # Holiday, bridge, Christmas and clock-change days are skipped: their ramps differ for known calendar reasons.
    delta = h.load_mw.diff()
    offset = (pd.DatetimeIndex(h.timestamp_local).tz_localize(None) - h.index.tz_localize(None)).total_seconds()
    key = [df.hour, df.dow >= 5, df.month, pd.Series(offset, index=h.index)]
    med = delta.groupby(key).transform("median")
    mad = (delta - med).abs().groupby(key).transform("median") * 1.4826
    z = (delta - med) / mad
    n_day = df.groupby("date_local").hour.transform("size")
    skip = (df.is_holiday == 1) | (df.near_holiday == 1) | (df.xmas_period == 1) | (n_day != 24)
    for start, end, n in runs_to_events((z.abs() >= Z_RAMP) & ~skip, h.index):
        rows.append(dict(method="data_quality", series="load_mw", start_utc=start, end_utc=end, n_hours=n,
                         direction="unusual_ramp", max_abs_z=z.loc[start:end].abs().max(), mean_residual_mw=np.nan,
                         mean_residual_pct=np.nan, detail=f"hour-to-hour change {delta[start]:+.0f} MW (typical {med[start]:+.0f} MW)"))
    return rows


def injection_test(s, n_per_case=300, seed=7):
    """Add synthetic anomalies to actual load (expected values held fixed) and measure detection recall."""
    rng = np.random.default_rng(seed)
    base = s.dropna(subset=["residual_mw"])
    base = base[~base.is_anomaly]
    scale = s.residual_mw.groupby(s.date_local.dt.year).transform(lambda x: mad_scale(x))
    out = []
    scored = s.robust_z.dropna().abs()
    for size_pct in (3, 5, 8, 12, 15):
        for sign in (+1, -1):
            idx = rng.choice(base.index, n_per_case, replace=False)
            injected = base.loc[idx, "residual_mw"] + sign * size_pct / 100 * base.loc[idx, "load_mw"]
            z = (injected / scale[idx]).abs()
            for thr in (3.0, 4.0, 5.0):
                out.append(dict(threshold_z=thr, size_pct=size_pct, direction="spike" if sign > 0 else "dip",
                                n=n_per_case, recall=float((z >= thr).mean()),
                                share_of_all_hours_flagged=float((scored >= thr).mean())))
    return pd.DataFrame(out), float(s.is_anomaly[s.robust_z.notna()].mean())


def main():
    h = pd.read_parquet("data/processed/de_hourly.parquet")
    df = build_features(h).join(h[["load_mw"]])
    n_day = df.groupby("date_local").size()
    complete = n_day.index[1:-1]                      # drop partial first/last day

    exp = expected_load(df)
    s = score_hours(df, exp)
    ev = demand_events(s)
    dr, daily = daily_residual_events(s, complete)
    sh, shape_score = daily_shape_events(h, df)
    events = pd.DataFrame(ev + dr + sh + data_quality_events(h, df))
    loc = lambda t: pd.DatetimeIndex(t).tz_convert("Europe/Berlin")
    events["start_local"], events["end_local"] = loc(events.start_utc), loc(events.end_utc)
    from features import german_national_holidays
    nat = german_national_holidays(range(2014, 2022))
    dst = set(n_day.index[n_day.isin([23, 25])].date) - {n_day.index[0].date(), n_day.index[-1].date()}
    days_of = lambda r: pd.date_range(r.start_local.tz_localize(None).normalize(), r.end_local.tz_localize(None).normalize())
    events["known_context"] = [
        "; ".join(dict.fromkeys(x for d in days_of(r) for x in explain(d, nat, dst).split("; ") if x))
        for r in events.itertuples()]
    events = events.sort_values(["method", "start_utc"]).reset_index(drop=True)
    events.insert(0, "event_id", range(1, len(events) + 1))

    inj, flag_rate = injection_test(s)
    s.to_parquet("data/processed/anomaly_scores.parquet")
    events.to_parquet("data/processed/anomaly_events.parquet")
    num = events.select_dtypes("number").columns
    events.assign(**{c: events[c].round(3) for c in num}).drop(columns=["start_utc", "end_utc"]).to_csv(
        "docs/anomaly_events.csv", index=False)
    inj.to_csv("docs/anomaly_injection_test.csv", index=False)

    print(f"expected-load model (leave-one-year-out) MAPE: {(s.residual_mw.abs() / s.load_mw).mean() * 100:.2f}%")
    print(f"hours scored: {s.robust_z.notna().sum()}, flagged: {int(s.is_anomaly.sum())} ({flag_rate:.2%})")
    print(events.groupby(["method", "direction"]).size().to_string())
    print("share of events with known calendar context:",
          events.groupby("method").known_context.apply(lambda x: f"{(x != '').mean():.0%}").to_dict())
    print("\ninjection test:\n" + inj.pivot_table(index="size_pct", columns="threshold_z", values="recall").round(2).to_string())
    print(inj.groupby("threshold_z").share_of_all_hours_flagged.first().round(4).to_string())


if __name__ == "__main__":
    main()
