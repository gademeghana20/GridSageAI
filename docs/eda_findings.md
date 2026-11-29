# Exploratory & statistical analysis: findings (Phase 4)

Source: `notebooks/03_exploratory_analysis.ipynb`, computed from `data/processed/de_hourly.parquet` (Germany national, hourly, 2015-01-01 to 2020-09-30 UTC, 50,400 hours). All numbers are observed data. None of them shows a cause. KPI table: `docs/kpis_by_year.csv`.

## 1. Distributions
| Measure | Median | 5th–95th percentile | Max | Note |
|---|---|---|---|---|
| Load | 55.1 GW | 39.9–70.8 GW | 77.5 GW | close to symmetric |
| Wind | 9.0 GW | 1.5–30.6 GW | 46.1 GW | right-skewed: many calm hours, a few very windy ones |
| Solar | 0.2 GW | 0–20.3 GW | 32.9 GW | near zero for about half the hours (night) |
| Day-ahead price | 36.2 EUR/MWh | 5.0–63.9 | 200 (min −90) | 17,540 priced hours, from 2018-09-30 only |

## 2. Seasonality (three cycles)
- **Yearly:** February has the highest mean load (60.0 GW) and May the lowest (52.3 GW).
- **Weekly:** Tuesday to Thursday are highest, Saturday is lower and Sunday lowest.
- **Daily:** load is lowest around 02:00–05:00 local time and peaks around 11:00, with a second smaller peak around 18:00. Weekdays and weekends share this shape.

## 3. Weekend effect (paired test)
Each week's weekend (Sat–Sun) is compared with the weekdays (Mon–Fri) of the same week, so season and year cancel out. 299 complete weeks were used.
- Weekend load averages **18.2% lower** (median 18.7%), with a 95% bootstrap CI of 17.8% to 18.6%.
- The weekend was lower in 99% of weeks. The paired t-test gives p ≈ 3.5e-208 and the Wilcoxon test p ≈ 9.6e-51.
- The yearly mean ranges from 17.3% to 18.9%. The weeks with no gap are holiday weeks such as Christmas, when weekday demand is already low.
- Weeks are not fully independent, so the p-values are indicative only. The effect size and its interval are the main result.

## 4. Correlations (Spearman, hourly)
| Pair | rho | Reading |
|---|---|---|
| Wind vs load | 0.07 | almost unrelated, because weather does not follow demand |
| Solar vs load | 0.44 | moderate, because both peak in daytime (coincidence of timing, not causation) |
| Price vs load | 0.53 | moderate |
| **Price vs residual load** | **0.82** | strong. Residual load = load − wind − solar |
| Price vs wind | −0.33 | windier hours tend to be cheaper |

Price follows residual load much more closely than total load. This is consistent with merit-order pricing, but the dataset alone cannot prove it. Price figures cover only about 2 years.

## 5. Autocorrelation of load
| Lag | 1 h | 12 h | 24 h | 48 h | 168 h (1 week) |
|---|---|---|---|---|---|
| ACF | 0.97 | 0.00 | 0.76 | 0.53 | **0.91** |

The same hour one week earlier predicts load better than the same hour one day earlier, because it matches the weekday. This makes seasonal-naive (lag 168 h) a strong baseline for Phase 5.

## 6. KPIs by local year
| Year | Avg load GW | Peak GW | Load factor | Total TWh | Wind+solar % of load | Min residual GW | Neg.-price hours | ENTSO-E MAPE |
|---|---|---|---|---|---|---|---|---|
| 2015 | 54.7 | 75.8 | 0.72 | 479.5* | 23.4 | 7.4 | – | 3.0% |
| 2016 | 55.4 | 76.6 | 0.72 | 487.0 | 22.9 | 6.3 | – | 3.6% |
| 2017 | 56.2 | 77.5 | 0.72 | 492.1 | 28.2 | 4.1 | – | 2.5% |
| 2018 | 57.0 | 76.9 | 0.74 | 498.9 | 30.0 | 2.4 | – (partial) | 2.8% |
| 2019 | 56.0 | 76.3 | 0.73 | 490.5 | 33.8 | 3.1 | 211 | 3.5% |
| 2020 (Jan–Sep) | 53.1 | 75.6 | 0.70 | – | 38.6 | 0.6 | – (partial) | 2.8% |

\* 2015 lacks its first local hour (8,759 h).

Notes on the table:
- 2020 averages and peaks are not comparable to full years, because the data covers January to September only and has no November or December winter months.
- "Wind+solar % of load" is not the renewable share, because it excludes hydro and biomass.

KPI definitions:
- **Load factor** = average load ÷ peak load.
- **Min residual** = lowest hourly value of load − wind − solar.
- **ENTSO-E MAPE** = mean absolute percentage error of the official day-ahead load forecast. This is the benchmark our models must beat.

## Implications for the next phases
- **Forecasting (Phase 5):**
  - Features: hour, weekday or weekend, month or season, lag 24 h and lag 168 h, and public holidays (not yet in the data).
  - Baselines: naive, seasonal naive (168 h), moving average.
  - Target: below the ENTSO-E forecast error of about 2.5–3.6%.
  - Treat spring 2020 separately (lower demand, coinciding with COVID-19 measures; no causal claim).
- **Anomaly detection (Phase 6):** judge anomalies against the expected value for the same hour and weekday. Holiday weeks will look anomalous unless holidays are modelled.
- **AI analyst (Phase 8):** use residual load to explain price movements, always with the caveat that this is an association.
