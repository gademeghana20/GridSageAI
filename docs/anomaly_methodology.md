# Anomaly detection: methodology and results (Phase 6)

This is an after-the-fact analysis of German hourly load from 2015 to September 2020, not real-time monitoring. A flagged event means "unusual compared with what calendar and recent history predict". It does not mean "wrong" and it does not identify a cause.

## Reproduce
```
python src/anomaly/detect.py            # writes data/processed/anomaly_*.parquet, docs/anomaly_events.csv, docs/anomaly_injection_test.csv
python src/database/load_anomalies.py   # SQL tables anomaly_hourly_score, anomaly_event, view vw_anomaly_daily + 3 reconciliation checks
```
Charts and discussion: `notebooks/05_anomaly_detection.ipynb`.

## Methods (`src/anomaly/detect.py`)
| Method | How | Threshold |
|---|---|---|
| **demand_residual** (hourly) | expected load from gradient boosting (Phase 5 features and settings), **cross-fitted leave-one-year-out**; robust z = residual ÷ (1.4826 × MAD of that year's residuals); consecutive flagged hours = 1 event | \|z\| ≥ 4 |
| **daily_residual** | daily residual as % of expected, robust z over all complete days | \|z\| ≥ 3.5 |
| **daily_shape** | IsolationForest on each 24-hour day's normalised load curve (hourly load ÷ daily mean) plus a weekend flag | about 1% of days |
| **data_quality: stuck_value** | same non-zero value for 4 or more consecutive hours (load, load forecast, solar, wind, onshore, offshore) | ≥ 4 h |
| **data_quality: unusual_ramp** | hour-to-hour load change vs. typical change for the same hour, weekday type, month and summer/winter time; holiday, bridge, Christmas and clock-change days skipped | robust \|z\| ≥ 6 |

Design choices:
- **Leave-one-year-out training:** the model never sees the year it scores, so it cannot learn that year's anomalies as "normal". This is unlike Phase 5, where future years could not be used. Here that is acceptable because the task is to describe the past, not forecast it.
- **Robust statistics (median/MAD):** the scale is not inflated by the anomalies themselves.
- **Warm-up:** the first 4 weeks of 2015 have no expectation (672 hours), because the 4-week history features don't exist yet. An earlier version scored them and wrongly flagged most of January 2015. That version was found during review and fixed.
- **Known context:** each event is tagged with calendar context that could explain it:
  - national or regional holidays (Corpus Christi, Epiphany, Assumption, Reformation Day, All Saints' Day)
  - Easter weekend
  - bridge days
  - the Christmas–New Year period
  - clock-change days
  - the COVID-19 restriction period (16 Mar – 31 May 2020)
  - "one week after a holiday", which is a **model artefact**, because the model uses last week's load as input

  Context is not proof of cause.

## Results
- The expected-load model has a MAPE of 2.31%.
- 49,728 hours were scored, and **353 (0.71%) were flagged**.

| Method | Events | With known context |
|---|---|---|
| demand_residual | 110 (44 above, 66 below expected) | 53% |
| daily_residual | 28 (11 above, 17 below) | 64% |
| daily_shape | 21 | 48% |
| data_quality | 46 (4 stuck, 42 ramps) | 28% |

Notable findings:
- **Regional holidays are the most common explanation.** Corpus Christi appears every year with about 13–18% lower load, and All Saints' Day also recurs. These are holidays in several large states but not nationwide, so the national-holiday model does not expect them.
- **21–22 Sep 2015: suspected data problem.** Load drops by about 11.3 GW within one hour at midday and recovers by about 11 GW the next morning. Three independent methods flag it. The value is kept as published. The anomaly table lets analyses exclude it.
- **Stuck values:** three offshore-wind runs in early January 2015 (4–5 h at about 515–535 MW) and one 20 MW solar run at night on 27–28 Aug 2019. All were kept as published and are now flagged.
- **No explanation found:** some above-expected days, e.g. 22 Dec 2016 and 27 Feb 2018. Weather is a plausible factor but is not in the dataset, so no cause is claimed.

## Sensitivity (injection test, `docs/anomaly_injection_test.csv`)
Synthetic spikes and dips were added to 300 random normal hours per case. The figures are the percentage of injected anomalies detected.

| Anomaly size | z ≥ 3 | **z ≥ 4 (used)** | z ≥ 5 |
|---|---|---|---|
| 3% | 5 | 0 | 0 |
| 5% | 19 | 6 | 0 |
| 8% | 54 | 27 | 10 |
| 12% | 90 | 72 | 45 |
| 15% | 97 | 89 | 70 |
| share of all hours flagged | 2.1% | 0.7% | 0.3% |

Deviations below about 5% can't be told apart from normal model error. Weather and regional or school holidays would sharpen the detector. Simplification: injected values do not feed back into the model's lag inputs, so the test measures the scoring step.

## Limitations
- There are no ground-truth anomaly labels. Validation relies on the injection test and plausibility (known calendar events).
- National load only. A single source (ENTSO-E via OPSD, licence unconfirmed).
- Thresholds are judgement calls, documented above. The z ≥ 3 and z ≥ 5 alternatives are quantified.
