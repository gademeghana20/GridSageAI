# Database design (SQL Server / LocalDB)

Database `GridSage` on `(localdb)\MSSQLLocalDB` (Windows authentication, local development only). It is not reachable from the cloud, so the deployed app will use a file-based data snapshot instead.

## Rebuild
```
python src/ingestion/download_opsd.py          # raw data + checksum
python src/preprocessing/clean_opsd.py         # cleaned parquet
python src/database/load_gridsage.py           # creates DB, schema, loads (idempotent)
sqlcmd -S "(localdb)\MSSQLLocalDB" -d GridSage -E -C -i sql/views/001_views.sql
python src/database/validate_load.py           # 22 reconciliation checks, non-zero exit on failure
python src/forecasting/run_backtest.py         # Phase 5 forecasts (see docs/forecasting_methodology.md)
python src/database/load_forecasts.py          # forecast table + view, reconciles MAPE vs docs/forecast_results.csv
python src/anomaly/detect.py                   # Phase 6 anomalies (see docs/anomaly_methodology.md)
python src/database/load_anomalies.py          # anomaly tables + view, 3 reconciliation checks
```
Reloading the fact table (`load_gridsage.py`) empties `forecast_backtest_hourly` and `anomaly_hourly_score` first because of their foreign keys, so re-run `load_forecasts.py` and `load_anomalies.py` afterwards.

## Tables
| Table | Grain | Rows | Notes |
|---|---|---|---|
| `dbo.dataset_metadata` | one per source dataset | 1 | Source, version, SHA-256, scope, licence status (currently UNCONFIRMED), coverage, load time |
| `dbo.dim_date` | one per Europe/Berlin local date | 2,101 | year, quarter, month, day, day_of_week (0 = Monday, fixed), is_weekend |
| `dbo.fact_energy_hourly` | one per UTC hour | 50,400 | PK `timestamp_utc`; FKs to `dataset_metadata` and `dim_date`; also `timestamp_local`, `utc_offset_min` (60/120), `hour_local` |

Measures in the fact table are nullable and are never replaced with zeros: `load_mw`, `load_forecast_mw`, `solar_mw`, `wind_mw`, `wind_onshore_mw`, `wind_offshore_mw`, `price_eur_mwh`, plus derived `solar_wind_mw` and `solar_wind_pct_of_load` (wind+solar relative to load, not total renewables).
Cleaning flags are kept as bit columns (`flag_solar_masked`, `flag_filled_*`) so any analysis can include or exclude altered hours.

Design choices
- UTC is the primary key because local time repeats an hour on autumn DST days. Local time and the offset are stored explicitly.
- `date_key` is the **local** date, so daily KPIs match the German calendar day.
- Decimal types: `DECIMAL(12,2)` for MW, `DECIMAL(10,2)` for EUR/MWh (source precision is whole MW and cents).
- `dbo.forecast_backtest_hourly` (Phase 5, `sql/schema/002_forecast_tables.sql`): one row per UTC hour × fold × model (168,665 rows), FK to the fact table; view `vw_forecast_accuracy_monthly` gives monthly MAE/MAPE/bias per model.
- `dbo.anomaly_hourly_score` (one row per UTC hour: expected load, residual, robust z, flag) and `dbo.anomaly_event` (one row per detected event with method, direction, size, detail and `known_context`), from `sql/schema/003_anomaly_tables.sql`; view `vw_anomaly_daily` counts events per local day and method.

## Views (`sql/views/001_views.sql`)
| View | Purpose |
|---|---|
| `vw_daily_energy` | Daily avg/peak/min load, load/solar/wind GWh, hours present, `is_complete_day` |
| `vw_monthly_energy` | Monthly aggregates over **complete days only** |
| `vw_hourly_profile` | Average load/solar/wind by local hour, weekday vs weekend |
| `vw_entsoe_forecast_error` | MAE / RMSE / MAPE of ENTSO-E's day-ahead forecast by year (benchmark) |

`is_complete_day` = 24 hours with one UTC offset, or a DST-change day with 23 or 25 hours. Exactly two days are incomplete: 2015-01-01 (23 h, data start) and 2020-10-01 (2 h, data end).

## Analytical queries (`sql/analytical_queries/001_core_analyses.sql`)
Nine read-only queries using CTEs, window functions (`RANK`, `LAG`, rolling `AVG ... ROWS BETWEEN`), conditional aggregation and the views above: top demand days, weekday vs weekend, 7-day rolling mean, MoM/YoY change, hourly profile, wind+solar % of load, forecast accuracy, negative-price hours, and a cleaning audit.

## Selected results (Germany, observed data)
- Weekend load is about 18% below weekday load every year (17.6% to 18.9%).
- Highest-demand day: 2017-12-13, peak 77,549 MW.
- ENTSO-E day-ahead forecast MAPE by year: 2.5% (2017) to 3.6% (2016); 2.8% in 2020. Our models should be judged against this.
- Wind+solar generation relative to load rose from about 23% (2015) to about 39% (2020, Jan-Sep).
- April 2020 load was 9.3% below April 2019 and May 2020 10.6% below May 2019. These coincide with COVID-19 restrictions; the data cannot show cause.
- Negative prices and other price statistics cover only about two years (price starts 2018-09-30).

## Validation (`src/database/validate_load.py`, 22/22 passing)
Row counts and range; foreign-key coverage; per-column count/sum/min/max versus the cleaned parquet; flag counts; annual mean load versus the **raw CSV**; daily and monthly view aggregates versus an independent pandas groupby; UTC offsets are only 60/120; the only incomplete days are the two boundary days.
