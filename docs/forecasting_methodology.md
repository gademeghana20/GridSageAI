# Day-ahead load forecasting: methodology and results (Phase 5)

## Task
Forecast all hourly values of Germany's national load for local day D (Europe/Berlin).

**Information rule:** only actual load up to the end of local day D-2 may be used, so every load lag is at least 48 hours. On the 25-hour autumn clock-change day, the last hour uses lag 49 instead.
- This rule is stricter than ENTSO-E's. They publish on D-1 and use weather forecasts.
- `src/forecasting/check_no_leakage.py` hides all load after D-2 and confirms the features are unchanged. It tests six days, including both clock-change days and a holiday.

## Reproduce
```
python src/forecasting/check_no_leakage.py   # must print 6x PASS
python src/forecasting/run_backtest.py       # writes docs/forecast_results.csv, data/processed/forecasts_backtest.parquet
python src/database/load_forecasts.py        # loads SQL table dbo.forecast_backtest_hourly + reconciles
```
Charts and discussion: `notebooks/04_forecasting.ipynb`.

## Evaluation design
| Fold | Train | Evaluate | Purpose |
|---|---|---|---|
| validation | 2015–2017 | 2018 | choose gradient-boosting settings (3 configurations) |
| test_2019 | 2015–2018 | 2019 | main result, untouched year |
| test_2020 | 2015–2019 | Jan–Sep 2020 | unusual year: COVID-19 period |

- Folds use local dates.
- Every model is scored on the same hours, meaning hours where actual load, the ENTSO-E forecast and all predictions exist.
- Metrics: MAE, RMSE, MAPE, bias (forecast minus actual), and MAPE split into holidays and other days.

## Features (`src/forecasting/features.py`)
- **Calendar:**
  - local hour, weekday, month
  - day-of-year sine and cosine
  - national public holiday (nine fixed or Easter-based holidays, plus the one-off 2017-10-31)
  - day next to a holiday
  - Christmas–New Year period
- **Load history:**
  - lags of 48, 72, 96, 120, 144, 168 and 336 hours
  - mean of the last fully known day
  - mean of the same hour over the last 4 weeks
  - whether the 168-hour lag fell on a holiday
- **Not used:** weather, regional or school holidays, prices. Adding weather would need a new, approved data source.

## Models
| Model | Description |
|---|---|
| Same hour 2 days ago | lag 48 h |
| Same hour last week | seasonal naive, lag 168 h |
| Avg same hour, last 4 weeks | moving average of the 168/336/504/672 h lags |
| Linear (ridge) | one-hot hour×weekday and month, plus flags and scaled lags |
| Gradient boosting | scikit-learn `HistGradientBoostingRegressor`, learning rate 0.05, 31 leaves, 600 iterations (chosen on 2018) |
| Hybrid | gradient boosting that also takes the ENTSO-E forecast as an input. **Not independent of ENTSO-E.** |
| ENTSO-E official | published day-ahead forecast (benchmark) |

## Results (MAPE %, identical hours per fold; full table in `docs/forecast_results.csv`)
| Model | 2018 (validation) | 2019 (test) | 2020 Jan–Sep |
|---|---|---|---|
| Gradient boosting (ours) | 2.66 | **2.34** | **2.51** |
| Hybrid: ENTSO-E + correction | 2.39 | 2.31 | 2.79 |
| ENTSO-E official | 2.78 | 3.52 | 2.81 |
| Linear (ridge) | 2.94 | 2.74 | 3.13 |
| Same hour last week | 4.61 | 4.74 | 4.30 |
| Avg same hour, last 4 weeks | 4.63 | 5.09 | 4.75 |
| Same hour 2 days ago | 13.34 | 13.58 | 12.88 |

## Interpretation and limitations
- **2019:** our model's error was about one-third lower than ENTSO-E's (2.34% vs 3.52%). Much of the gap comes from ENTSO-E's systematic under-forecast in 2019 (bias −1.33 GW on average). In 2018 the two were close (2.66% vs 2.78%).
- **Holidays:** this is the weak spot. Our holiday MAPE is about 4.1–4.2%, against 2.3–2.6% on other days. ENTSO-E was better on holidays in 2018 and 2019.
- **2020:**
  - Both forecasts had higher errors in March and April 2020, which coincide with COVID-19 measures.
  - ENTSO-E was more accurate than ours in June–August 2020.
  - Our model over-forecast by +0.3 GW on average over January–September.
- **Hybrid model:** best in 2018 and 2019 but not in 2020. It depends on ENTSO-E's forecast being available.
- **Scope:** these are back-tests on historical data, not live forecasts. A single country and a single source (ENTSO-E via OPSD, licence unconfirmed).
- **Next improvements:** weather (temperature) forecasts, regional and school holidays, and prediction intervals.
