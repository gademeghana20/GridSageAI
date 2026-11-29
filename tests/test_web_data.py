"""Check that the React website's JSON (web/public/data) matches the verified pipeline outputs.

Run from the repo root after src/app_data/export_web_json.py:  python tests/test_web_data.py   (non-zero exit on failure)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

W, APP = Path("web/public/data"), Path("data/app")
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def load(n):
    return json.loads((W / f"{n}.json").read_text(encoding="utf-8"))


ov, pa, fc, an = load("overview"), load("patterns"), load("forecasting"), load("anomalies")
h = pd.read_parquet(APP / "hourly.parquet")
k = pd.read_parquet(APP / "kpis_by_year.parquet").set_index("year")
fm = pd.read_csv("docs/forecast_results.csv")
ev = pd.read_parquet(APP / "anomaly_events.parquet")
sc = pd.read_parquet(APP / "anomaly_scores.parquet")

# overview
check("2019 consumption = 490.48 TWh", ov["kpis"][4]["year"] == 2019 and abs(ov["kpis"][4]["totalTwh"] - 490.48) < 0.01)
check("yearly KPIs match snapshot", all(abs(x["windSolarPct"] - k.loc[x["year"], "wind_solar_share_pct"]) < 0.05
                                         and abs(x["peakLoadGw"] - k.loc[x["year"], "peak_load_gw"]) < 0.001 for x in ov["kpis"]))
check("daily series = 2,099 complete days", len(ov["daily"]["date"]) == 2099 == ov["headline"]["days"])
check("headline MAPE 2.34 vs 3.52", (ov["headline"]["oursMape2019"], ov["headline"]["entsoeMape2019"]) == (2.34, 3.52))

# patterns: sums/counts must reproduce the overall mean load exactly
s = sum(r[3] for r in pa["profile"]); n = sum(r[4] for r in pa["profile"])
check("profile sums reproduce mean load", abs(s / n - h.load_mw.mean()) < 0.5, f"({s / n:.1f} vs {h.load_mw.mean():.1f} MW)")
s2 = sum(r[3] for r in pa["heatmap"]); n2 = sum(r[4] for r in pa["heatmap"])
check("heatmap covers every hour", n2 == h.load_mw.notna().sum() and abs(s2 - s) <= 0.5 * (len(pa["heatmap"]) + len(pa["profile"])),
      f"(sums differ by {abs(s2 - s):.0f} MW of {s:,.0f}: per-cell rounding)")
check("price correlations consistent across pages",
      (pa["price"]["rhoLoad"], pa["price"]["rhoResidual"]) == (ov["headline"]["rhoLoad"], ov["headline"]["rhoResidual"]))

# forecasting
m = pd.DataFrame(fc["metrics"]).merge(fm, on=["fold", "model"])
check("forecast metrics match docs/forecast_results.csv", len(m) == len(fm) == 21 and np.allclose(m.mape, m.mape_pct, atol=0.006))
f19 = fc["folds"]["test_2019"]
a = np.array(f19["actual"], float); g = np.array(f19["gradient_boosting"], float); e = np.array(f19["entsoe_day_ahead"], float)
ok = ~np.isnan(a) & ~np.isnan(g) & ~np.isnan(e)
mape = np.mean(np.abs(g[ok] - a[ok]) / a[ok]) * 100
check("2019 MAPE recomputed from hourly JSON", abs(mape - 2.34) < 0.01, f"({mape:.3f}%)")
check("2019 series covers the whole year (8,760 h)", len(f19["actual"]) == 8760)

# anomalies
check("353 flagged hours / 205 events", len(an["flagged"]) == int(sc.is_anomaly.sum()) == 353 and len(an["events"]) == len(ev) == 205)
check("hourly anomaly series complete", len(an["actual"]) == len(an["expected"]) == len(sc) == 50400)
check("event positions inside series", all(0 <= x["start"] <= x["end"] < 50400 for x in an["events"]))
cc = next(x for x in an["events"] if x["method"] == "daily_residual" and "Corpus Christi" in x["context"] and x["pct"] == -14.0)
check("Corpus Christi 2019 event at local midnight 20 June", pd.Timestamp(an["startUtc"]) + pd.Timedelta(hours=cc["start"])
      == pd.Timestamp("2019-06-19 22:00", tz="UTC"))

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
