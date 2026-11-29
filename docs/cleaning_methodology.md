# Cleaning methodology (OPSD, Germany)

Implemented in `src/preprocessing/clean_opsd.py`; validated in `notebooks/02_data_cleaning.ipynb`.
Input `data/raw/opsd/time_series_60min_singleindex.csv` is never modified. Output (`data/processed/de_hourly.parquet`, git-ignored, regenerate with the script) has 50,400 hourly rows, 2015-01-01 00:00 UTC to 2020-09-30 23:00 UTC.

## Rules and reasoning
| # | Rule | Affected | Why |
|---|---|---|---|
| 1 | Keep only 7 German columns (load, load forecast, solar, wind total/onshore/offshore, DE-LU price) | 299 -> 7 data columns | Scope is Germany national level |
| 2 | Drop the first row (2014-12-31 23:00 UTC) | 1 row | Entirely empty in the kept columns; precedes ENTSO-E coverage |
| 3 | Mask solar > 50 MW in local hours 22:00-03:59 (Europe/Berlin) | **2 values** (2019-05-18 20:00 and 21:00 UTC, both 1,716 MW, repeating a prior reading after sunset, then 0) | Physically implausible. Masked values are set to empty and flagged, **not interpolated**. |
| 4 | Linear (time) interpolation only for gaps <= 3 hours | 2 wind hours (and 2 offshore hours) | Longer gaps are 24-hour blocks or a 7-hour block; interpolating them would invent a daily cycle. They stay empty. |
| 5 | Nothing else changed | - | No outlier removal, no rescaling. Negative prices (484 hours) are real market outcomes and are kept. |

Every changed cell has a flag: `flag_solar_masked`, `flag_filled_solar_mw`, `flag_filled_wind_mw`, `flag_filled_wind_onshore_mw`, `flag_filled_wind_offshore_mw`.

## Not cleaned (by design)
- **Load:** 0 missing hours, unchanged.
- **Load forecast:** one 24-hour gap (starting 2018-09-23 22:00 UTC) stays empty. Forecast-comparison metrics must exclude it.
- **Wind total/onshore/offshore:** three 24-hour gaps remain (72 hours each; offshore 72, onshore 72).
- **Solar:** 105 hours empty (blocks of 7, 24, 24, 24, 24 and 2 hours). Two of these are the masked values.
- **Price:** 65.2% empty because it only exists from 2018-09-30 23:00 UTC (DE-LU bidding zone). Price analysis covers about two years.
- **Small night-time solar values** (<= 50 MW, e.g. a flat 20 MW on 2019-08-27/28) are kept as published and treated as a reporting artefact of small magnitude.

## Derived fields added
`solar_wind_mw` = solar + wind (empty if either is empty); `solar_wind_pct_of_load` = 100 x that / load. This is **wind+solar generation relative to load**, not a share of all generation and not total renewables (biomass, hydro etc. are not in this dataset).
Time features: `timestamp_local` (Europe/Berlin), `year`, `month`, `hour_local`, `day_of_week` (0 = Monday), `is_weekend`.

## Pitfalls for later analysis
- `year` is the **local** year; grouping by `timestamp_utc.year` gives slightly different totals near New Year.
- Local calendar days are not always 24 hours: 6 spring days have 23 hours, 5 autumn days have 25, the first day (2015-01-01) has 23 hours and the last (2020-10-01) has 2. Daily aggregates must handle partial days.
- 2020 (Jan-Sep) shows lower load in spring, coinciding with COVID-19 restrictions; the data cannot show the cause.

## Validation results (notebook 02)
- Only the documented cells differ from the raw file, and every one is flagged.
- Unchanged-column check: load, load forecast, onshore wind and price have 0 changed cells.
- Independent cross-check: annual mean load computed directly from the raw file equals the cleaned value for every year.
- Index is unique and strictly hourly.
