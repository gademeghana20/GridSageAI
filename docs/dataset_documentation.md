# Dataset documentation: OPSD hourly time series

## Identification
| Item | Value |
|---|---|
| Name | Open Power System Data - Time series (hourly file) |
| Source organization | Open Power System Data (OPSD); underlying data from ENTSO-E Transparency Platform |
| Version used | 2020-10-06 |
| Official page | https://data.open-power-system-data.org/time_series/2020-10-06 |
| File | `time_series_60min_singleindex.csv` (130,339,665 bytes) |
| SHA-256 | `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8` (matches the hash in OPSD's `datapackage.json`) |
| Downloaded | 2026-11-25, via `src/ingestion/download_opsd.py` |
| Raw location | `data/raw/opsd/` (git-ignored, never modified) |

## Licence and terms of use (reviewed 2026-11-29; this is not legal advice)
**OPSD (the package):**
- `datapackage.json` has no licence field, and the package README gives no licence name.
- OPSD's "CC BY 4.0" notice covers its *website text* ("Text on this website is licensed under CC BY 4.0. Figures and logos are subject to copyright." - open-power-system-data.org/legal).
- OPSD's legal page describes ENTSO-E's terms as restrictive.
- OPSD asks for this attribution (README, "License and attribution"): *Open Power System Data. 2020. Data Package Time series. Version 2020-10-06. https://doi.org/10.25832/time_series/2020-10-06. (Primary data from various sources, for a complete list see URL).*

**ENTSO-E Transparency Platform (the original source):**
- Source: "General Terms and Conditions for the Use of the ENTSO-E Transparency Platform", **June 2015 version**, a PDF linked from OPSD's legal page.
- Section II.2, clause 5: when using the data "for any purpose whatsoever", the Data User shall:
  - use it "in good faith" and follow "good business practices regarding the re-use of publicly available data"
  - "mention the ENTSO-E Transparency Platform as the source of publication of the data"
  - not use the ENTSO-E name in a way suggesting sponsorship or endorsement
  - "not cause prejudice to the copyright or related right on a Transparency Platform Data, which may be owned by the concerned Primary Owner of Data". Where there is such a risk, seek the holder's prior agreement.
- Prohibited uses include damage to the reputation of ENTSO-E, its members or data owners, and "commercial solicitation".
- Clause 6: ENTSO-E does not check accuracy, and users use the data "under its sole responsibility".
- Clause 8: the right to use is "non-exclusive and worldwide ... for an unlimited term ... not sub-licensable or transferable".

**Not confirmed:**
- Whether a newer version of the Transparency Platform terms exists. The current terms page could not be loaded (HTTP 400).
- The separate ENTSO-E *website* disclaimer restricts site content to "non-commercial, personal use". It does not say it governs Transparency Platform data.

**Reading for this project:**
- The project is a non-commercial portfolio. It shows aggregated analyses and derived values with source attribution, which appears consistent with the June 2015 Transparency Platform terms, provided ENTSO-E is named as the source, OPSD is cited, and no endorsement is implied.
- Residual uncertainty: possible newer terms, and possible copyright claims by the grid operators as primary data owners.
- The raw file is never committed. Whether to publish is the project owner's decision.

## Coverage
| Item | Value |
|---|---|
| Geography | 32 European countries (national, control-area and bidding-zone series) |
| Primary scope for GridSage | Germany (`DE_*` national columns) |
| Time coverage | 2014-12-31 23:00 UTC to 2020-09-30 23:00 UTC (the first row is empty; real data starts 2015-01-01 00:00 UTC) |
| Frequency | Hourly, 50,400 consecutive hours, no duplicate timestamps, no skipped hours |
| Size | 50,401 rows x 300 columns |
| Timestamps | `utc_timestamp` (use this) and `cet_cest_timestamp` (local time, has DST shifts) |
| Nature | Historical observed data. The dataset ends in September 2020; it is not live data. |

## Germany columns used (all MW unless noted)
| Column | Meaning | Missing % | Valid range |
|---|---|---|---|
| `DE_load_actual_entsoe_transparency` | Total load in Germany | 0.00 | 2015-01-01 to 2020-09-30 |
| `DE_load_forecast_entsoe_transparency` | ENTSO-E day-ahead load forecast (benchmark for our models) | 0.05 | same |
| `DE_solar_generation_actual` | Actual solar generation | 0.21 | same |
| `DE_wind_generation_actual` | Total wind generation | 0.15 | same |
| `DE_wind_onshore_generation_actual` / `..._offshore_...` | Wind split | 0.14 / 0.15 | same |
| `DE_LU_price_day_ahead` | Day-ahead price, DE-LU bidding zone (EUR/MWh) | **65.20** | **2018-09-30 23:00 UTC onward only** |

Also available but not yet used: control-area series (50Hertz, Amprion, TenneT, TransnetBW), capacities and profiles, and other countries.

## Profiling findings (notebook `notebooks/01_data_profiling.ipynb`)
- **Completeness:** German actual load has no missing hours. Other series are missing 0.1-0.2% of hours; the longest gap is 24 consecutive hours.
- **Price caveat:** price exists only from late September 2018 (17,540 hours). Any price analysis covers about 2 years, not the full period. Price has 484 negative-price hours (min -90.01, max 200.04 EUR/MWh); these are real market outcomes, not errors.
- **Plausibility:** no negative or zero load; no negative generation; wind onshore + offshore matches total wind within 69 MW at most.
- **Solar at night (resolved in cleaning):** the earlier "385 MW at night" came from checking UTC hours, which include early-summer daylight. In local dark hours only 2 values are clearly implausible (1,716 MW on 2019-05-18); see `docs/cleaning_methodology.md`.
- **Weekly pattern:** mean load is about 57-59 GW on weekdays and 46-50 GW on weekends (Sat 49.6, Sun 45.9 GW).
- **2020 vs earlier years:** monthly mean load in April-June 2020 is below every earlier year for those months (e.g. April 2020 49.4 GW vs 52.7-54.7 GW in 2015-2019). This coincides with COVID-19 restrictions but the dataset cannot establish the cause. 2020 must be treated carefully in forecasting (possible structural change).

## Limitations
- Germany-level data only represents the whole country; no building, facility or sub-national claims.
- Dataset ends September 2020.
- ENTSO-E reports can be revised; values are as published in this package.
- No weather data is included. Weather would need a matching source for the same geography and period before any join.
