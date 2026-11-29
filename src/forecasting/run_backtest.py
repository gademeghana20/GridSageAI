"""Chronological back-test of day-ahead load forecasts for Germany.

Run from the repo root with the venv active:  python src/forecasting/run_backtest.py
Folds (local dates; each model is retrained on all data before the evaluation period):
  validation : train 2015-2017, evaluate 2018   (used to choose model settings)
  test_2019  : train 2015-2018, evaluate 2019   (main, untouched test year)
  test_2020  : train 2015-2019, evaluate 2020-01..09 (unusual year: COVID-19 period)
Every model is scored on the same hours: those where actual load, the ENTSO-E forecast and all model
predictions exist. Writes docs/forecast_results.csv and data/processed/forecasts_backtest.parquet.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import LOAD_LAGS_H, build_features  # noqa: E402

FOLDS = {"validation": ("2018-01-01", "2019-01-01"),
         "test_2019": ("2019-01-01", "2020-01-01"),
         "test_2020": ("2020-01-01", "2020-10-01")}
NUM = [f"load_lag_{l}" for l in LOAD_LAGS_H] + ["load_mean_24h_to_lag48", "load_mean_same_hour_4w", "doy_sin", "doy_cos"]
FLAGS = ["is_holiday", "near_holiday", "xmas_period", "load_lag168_was_holiday"]
TREE = ["hour", "dow", "month"] + FLAGS + NUM
HGB_GRID = [dict(learning_rate=0.05, max_leaf_nodes=31, max_iter=600),
            dict(learning_rate=0.05, max_leaf_nodes=63, max_iter=600),
            dict(learning_rate=0.1, max_leaf_nodes=31, max_iter=300)]


def metrics(y, p):
    e = y - p
    return {"mae_mw": np.abs(e).mean(), "rmse_mw": np.sqrt((e ** 2).mean()), "mape_pct": (np.abs(e) / y).mean() * 100,
            "bias_mw": (p - y).mean()}


def ridge_model():
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), ["hour_dow", "month"]),
                             ("flags", "passthrough", FLAGS), ("num", StandardScaler(), NUM)])
    return make_pipeline(pre, Ridge(alpha=1.0))


def hgb(params, cols):
    return HistGradientBoostingRegressor(loss="squared_error", random_state=0, **params), cols


def fit_predict(model, cols, tr, te):
    tr = tr.dropna(subset=["load_mw"])
    model.fit(tr[cols], tr.load_mw)
    return model.predict(te[cols])


def run_fold(df, start, end, hgb_params):
    tr = df[df.date_local < start]
    te = df[(df.date_local >= start) & (df.date_local < end)].copy()
    preds = {
        "naive_48h": te.load_lag_48.values,
        "seasonal_naive_168h": te.load_lag_168.values,
        "ma_same_hour_4w": te.load_mean_same_hour_4w.values,
        "ridge": fit_predict(ridge_model(), ["hour_dow", "month"] + FLAGS + NUM,
                             tr.dropna(subset=NUM), te),
    }
    m, cols = hgb(hgb_params, TREE)
    preds["gradient_boosting"] = fit_predict(m, cols, tr, te)
    m, cols = hgb(hgb_params, TREE + ["load_forecast_mw"])
    preds["hybrid_entsoe_plus_gb"] = fit_predict(m, cols, tr, te)
    preds["entsoe_day_ahead"] = te.load_forecast_mw.values
    for k, v in preds.items():
        te[f"pred_{k}"] = v
    return te


def score(te):
    pcols = [c for c in te if c.startswith("pred_")]
    ok = te.dropna(subset=["load_mw"] + pcols)
    rows = []
    for c in pcols:
        r = {"model": c[5:], "n_hours": len(ok), **metrics(ok.load_mw, ok[c])}
        hol = ok.is_holiday == 1
        r["mape_holidays_pct"] = metrics(ok.load_mw[hol], ok[c][hol])["mape_pct"] if hol.any() else np.nan
        r["mape_non_holidays_pct"] = metrics(ok.load_mw[~hol], ok[c][~hol])["mape_pct"]
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    h = pd.read_parquet("data/processed/de_hourly.parquet")
    df = build_features(h).join(h[["load_mw", "load_forecast_mw"]])

    # choose gradient-boosting settings on the validation year only
    vs, ve = FOLDS["validation"]
    tr, va = df[df.date_local < vs], df[(df.date_local >= vs) & (df.date_local < ve)]
    best, best_mape = None, np.inf
    for p in HGB_GRID:
        m, cols = hgb(p, TREE)
        pred = fit_predict(m, cols, tr, va)
        ok = va.load_mw.notna()
        mape = (np.abs(va.load_mw[ok] - pred[ok.values]) / va.load_mw[ok]).mean() * 100
        print(f"validation HGB {p}: MAPE {mape:.3f}%")
        if mape < best_mape:
            best, best_mape = p, mape
    print("chosen:", best)

    results, preds = [], []
    for fold, (s, e) in FOLDS.items():
        te = run_fold(df, s, e, best)
        sc = score(te).assign(fold=fold)
        results.append(sc)
        preds.append(te.assign(fold=fold)[["fold", "date_local", "is_holiday", "load_mw"] + [c for c in te if c.startswith("pred_")]])
        print(f"\n== {fold} ({s} .. {e}) ==")
        print(sc.drop(columns="fold").sort_values("mape_pct").round(2).to_string(index=False))

    res = pd.concat(results)[["fold", "model", "n_hours", "mae_mw", "rmse_mw", "mape_pct", "bias_mw",
                              "mape_holidays_pct", "mape_non_holidays_pct"]]
    res.round(4).to_csv("docs/forecast_results.csv", index=False)
    pd.concat(preds).to_parquet("data/processed/forecasts_backtest.parquet")
    print("\nwrote docs/forecast_results.csv and data/processed/forecasts_backtest.parquet")


if __name__ == "__main__":
    main()
