# GridSage AI

**Energy demand intelligence for Germany's power grid, from six years of raw hourly data to clear, verified answers.**

Electricity demand rises and falls every hour. GridSage takes the public grid data for Germany (2015 – Sep 2020) and works through the whole process:
- cleans it carefully and stores it in a database
- finds the patterns
- forecasts tomorrow's demand hour by hour
- flags hours that look unusual

It presents everything in an interactive website, with an AI analyst that answers plain-English questions from the same numbers.

[![CI](https://github.com/gademeghana20/GridSageAI/actions/workflows/ci.yml/badge.svg)](https://github.com/gademeghana20/GridSageAI/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![SQL Server](https://img.shields.io/badge/SQL%20Server-T--SQL-CC2927)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E)
![React 18](https://img.shields.io/badge/React-18-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6)
![Claude API](https://img.shields.io/badge/Claude-API-D97757)
![Supabase Auth](https://img.shields.io/badge/Supabase-Auth-3ECF8E)
![Netlify](https://img.shields.io/badge/Netlify-live-00C7B7)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

### Live demo: **<https://gridsageai-w7x9.netlify.app>**

Open it and click **Use demo account** on the sign-in page. No sign-up needed.

![The GridSage sign-in page with the animated power-grid background](docs/images/signin.png)

**About this project:** I'm Meghana Gade. I built GridSage on my own as an end-to-end data analytics portfolio project, covering data cleaning, SQL modelling, statistics, forecasting, anomaly detection, an AI analyst and a production website. All figures come from public historical data.

**Built with**

- **Data and analysis:** Python 3.12, pandas, NumPy, SciPy, statsmodels, Jupyter
- **Database:** SQL Server (LocalDB), T-SQL views with window functions (`LAG`, `RANK`, rolling averages), pyodbc
- **Machine learning:** scikit-learn (gradient boosting, ridge regression, IsolationForest)
- **AI:** Claude API (`claude-opus-5-5`) with tool use and strict schemas, behind a FastAPI service
- **Website:** React 18, TypeScript (strict), Vite, Tailwind CSS, Recharts, Supabase Auth
- **Hosting:** Netlify (website), Supabase (sign-in), GitHub (code)
- **Quality:** 22 database reconciliation checks, a forecast leakage test, a synthetic anomaly test, and automated tests for the data, API, AI analyst and dashboards, browser and accessibility tests, and GitHub Actions CI

---

## Contents

1. [Try the live demo](#1-try-the-live-demo)
2. [What the project answers](#2-what-the-project-answers)
3. [Key findings](#3-key-findings)
4. [How the data flows](#4-how-the-data-flows)
5. [The website, page by page](#5-the-website-page-by-page)
6. [The data and how it was cleaned](#6-the-data-and-how-it-was-cleaned)
7. [The database](#7-the-database)
8. [Statistical analysis](#8-statistical-analysis)
9. [Forecasting](#9-forecasting)
10. [Anomaly detection](#10-anomaly-detection)
11. [The AI Energy Analyst](#11-the-ai-energy-analyst)
12. [Architecture](#12-architecture)
13. [Security and privacy](#13-security-and-privacy)
14. [Testing and quality checks](#14-testing-and-quality-checks)
15. [Run it on your computer](#15-run-it-on-your-computer)
16. [Settings reference](#16-settings-reference)
17. [Deploying it](#17-deploying-it)
18. [Project layout](#18-project-layout)
19. [API reference](#19-api-reference)
20. [Known limits, and what was left out on purpose](#20-known-limits-and-what-was-left-out-on-purpose)
21. [Data source, credits and licence](#21-data-source-credits-and-licence)

---

## 1. Try the live demo

**<https://gridsageai-w7x9.netlify.app>**

| Step | What to do |
|---|---|
| **Sign in** | Click **Use demo account**, or type `demo@gridsage.app` with the demo password. |
| **Overview** | Read the 2019 headline numbers, then use the year buttons on the demand chart. |
| **Patterns** | Change the year range and hover over the hour × month heatmap. |
| **Forecasting** | Switch between 2019 and 2020, pick any week, and turn forecasts on and off. |
| **Anomalies** | Click an event in the list to see it on the chart, with its calendar explanation. |
| **Theme** | The sun/moon button switches between dark (default) and light mode. |

Things worth knowing:

- **Everything is historical**, from Germany's national grid, 1 Jan 2015 to 30 Sep 2020. Nothing is live.
- **The demo account is shared.** Sign-up is switched off, so only the demo account (and accounts the owner creates) can sign in.
- **The AI Analyst page shows "Not connected" on the live site.** The analyst needs the API running with an Anthropic key (see [section 11](#11-the-ai-energy-analyst)). It works locally.
- **Every chart has a Table button**, so the exact numbers are always one click away.

---

## 2. What the project answers

| The question | How GridSage answers it |
|---|---|
| "When does Germany use the most electricity?" | Daily, weekly and seasonal patterns, an hour × month heatmap, and the weekend effect, with a statistical test. |
| "How much comes from wind and sun?" | Wind + solar relative to demand, by year, and how 2019 demand was met. |
| "What drives the electricity price?" | Price compared with total demand and with *residual* demand (demand minus wind and solar). |
| "Can we predict tomorrow's demand?" | A day-ahead forecast for every hour, tested on a year the model never saw and compared with the official ENTSO-E forecast. |
| "Which hours were unusual, and why?" | Anomaly detection that flags unusual hours and days, and checks each one against holidays and other calendar events. |
| "Can I just ask?" | An AI analyst that answers in plain English, using only fixed, read-only lookups, and shows the data behind every answer. |
| "Can I trust the numbers?" | Every step is checked against an independent source: the raw file, SQL versus Python, the leakage test, and the JSON versus the source data. |

---

## 3. Key findings

| Topic | Finding |
|---|---|
| ⚡ **Demand** | Germany used **490 TWh** in 2019. The highest hourly demand in the data was **77.5 GW** (13 Dec 2017). |
| 📅 **Cycles** | Three cycles overlap:<br>• **Daily:** lowest around 02:00–05:00, peak around **11:00**, smaller peak around 18:00.<br>• **Weekly:** Tuesday–Thursday highest, Sunday lowest.<br>• **Yearly:** **February** highest (60.0 GW average), **May** lowest (52.3 GW). |
| 🗓️ **Weekends** | Weekend demand is **18.2% lower** than weekdays of the same week (95% CI 17.8–18.6%). It was lower in **99% of 299 weeks**. |
| 🌬️ **Wind + solar** | Grew from **23%** of demand (2015) to **39%** (Jan–Sep 2020). In 2019: wind 124 TWh, solar 42 TWh. |
| 💶 **Prices** | Price follows **residual load** (rank correlation **0.82**) far more than total load (**0.54**). There were 211 negative-price hours in 2019. |
| 📈 **Forecasting** | Gradient boosting: **2.34% MAPE** in 2019 vs **3.52%** for ENTSO-E's official forecast. In 2018 the two were close (2.66% vs 2.78%); much of the 2019 gap is because the official forecast ran **~1.3 GW low** that year. |
| 🚨 **Anomalies** | **353 unusual hours** (0.71%) and 205 events. **55%** of demand events match a calendar event, most often regional holidays such as **Corpus Christi** (about 13–18% lower demand). |
| 🦠 **2020** | April and May 2020 demand was about 9% and 11% below the same months of 2019. This coincides with COVID-19 restrictions; the data alone cannot prove the cause. |

All figures are observed historical data. Relationships shown are associations, not proven causes.

---

## 4. How the data flows

```mermaid
flowchart LR
    A["OPSD time series<br/>(ENTSO-E source)<br/>hourly CSV, 130 MB"] --> B["1 · Ingest<br/>download + SHA-256 check"]
    B --> C["2 · Clean<br/>7 columns, flag every change"]
    C --> D[("3 · SQL Server<br/>star schema + views")]
    C --> E["4 · Analyse<br/>statistics, KPIs"]
    C --> F["5 · Forecast<br/>back-test vs ENTSO-E"]
    C --> G["6 · Detect anomalies<br/>+ calendar context"]
    F --> D
    G --> D
    E & F & G --> H["7 · Verified snapshot<br/>Parquet + JSON"]
    H --> I["React website<br/>(Netlify)"]
    H --> J["FastAPI"]
    J --> K["Claude AI analyst<br/>9 read-only tools"]
    K --> I
```

| Step | What happens | Where |
|---|---|---|
| 1. Ingest | Downloads the hourly OPSD package and checks it against its published SHA-256 checksum. | `src/ingestion/download_opsd.py` |
| 2. Clean | Keeps Germany's 7 columns, removes impossible values, fills only short gaps, and flags every change. | `src/preprocessing/clean_opsd.py` |
| 3. Database | Loads SQL Server, builds analytical views, and runs 22 reconciliation checks. | `src/database/`, `sql/` |
| 4. Analyse | Distributions, seasonality, a paired weekend test, correlations, autocorrelation and yearly KPIs. | `notebooks/03_exploratory_analysis.ipynb` |
| 5. Forecast | A chronological back-test of baselines, ridge and gradient boosting against the official forecast. | `src/forecasting/` |
| 6. Anomalies | A leave-one-year-out expected-load model, robust z-scores, IsolationForest, data-quality rules and calendar context. | `src/anomaly/detect.py` |
| 7. Serve | A compact verified snapshot feeds the website (JSON) and the API (Parquet). | `src/app_data/` |

---

## 5. The website, page by page

The website is a React + TypeScript app with an "energy control room" design:
- dark-first, with a light mode
- slim top navigation
- instrument-style panels with monospace numbers
- a red ColorBrewer palette, with chart colours checked for colour-blind readers

Every chart has a **Table** view, and every chart shows exact values on hover.

### Sign-in

The visitor signs in with email and password (Supabase Auth), or with one click on **Use demo account**. Dashboard pages send signed-out visitors back here. Wrong passwords get a friendly message.

### Overview: "the big picture at a glance"

| Section | What it shows |
|---|---|
| **2019 at a glance** | Electricity used, peak demand, wind + solar share and forecast error, with mini trend lines across the years. |
| **How 2019 demand was met** | A donut chart: wind, solar and the rest of demand (other generation and net imports). |
| **The weekend effect** | How much lower weekend demand is, for every year. |
| **Demand over time** | Daily demand (7- and 28-day averages), with a filter for all years or one year. |
| **Wind + solar relative to demand** | Yearly trend from 23% to 39%. |
| **Key findings** | Four cards that link to the detailed pages. |

![Overview](docs/images/overview.png)

### Demand patterns: "when does Germany use electricity?"

| Chart | What it shows |
|---|---|
| **A typical day** | Average demand by hour, weekday vs weekend (dashed). |
| **Average load by weekday** | Monday to Sunday. |
| **Load by hour and month** | A heatmap using the red palette. Hover over any cell for its value. |
| **What moves the price?** | Price vs total load and vs residual load (2,500-hour sample, Sep 2018 – Sep 2020). |

A **year-range filter** recomputes every chart exactly in the browser from sums and counts, rather than by averaging averages.

![Demand patterns](docs/images/patterns.png)

### Forecasting: "predicting tomorrow's demand, hour by hour"

| Section | What it shows |
|---|---|
| **Test period** | 2019 (the unseen test year) or Jan–Sep 2020 (the COVID-19 period). |
| **KPI panels** | GridSage error, the official ENTSO-E error, and the 2018 validation result. |
| **Error by model** | All seven models compared on identical hours. |
| **Error by month** | GridSage vs ENTSO-E (dashed), month by month. |
| **Actual vs forecast for one week** | Pick any week and show up to three forecasts against the actual demand. |
| **Read with care** | The honest context: ENTSO-E's 2019 bias, no weather data, and weaker results on holidays. |

![Forecasting](docs/images/forecasting.png)

### Anomalies: "which hours and days were unusual?"

| Section | What it shows |
|---|---|
| **KPI panels** | Hours flagged, events detected, and the share with a known calendar explanation. |
| **Filters** | Method, context (known / unexplained) and year. |
| **When anomalies happened** | Events per quarter, split by whether an explanation was found. |
| **Event list + detail** | Click an event to see actual vs expected demand around it, with flagged hours marked. |
| **How sensitive is the detector?** | The share of synthetic spikes and dips that were caught, by size and threshold. |

![Anomalies](docs/images/anomalies.png)

### AI Analyst: "ask the data in plain English"

A chat with the GridSage Energy Analyst, with example questions to click. Under each answer, **Data used** lists the lookups behind it (for example *Day summary · 2019-06-20*). On the live site the page shows *Not connected* (see [section 11](#11-the-ai-energy-analyst)).

![AI Analyst](docs/images/analyst.png)

### About

How the numbers are made (6 steps), how the results were checked, limitations, and the data credits.

![About](docs/images/about.png)

| Light mode | On a phone |
|---|---|
| ![Light mode](docs/images/overview-light.png) | <img src="docs/images/mobile.png" alt="Mobile" width="260"> |

---

## 6. The data and how it was cleaned

**Source:** Open Power System Data (OPSD), *Time series*, version **2020-10-06**, hourly. The original source is the **ENTSO-E Transparency Platform**. The file is 130 MB, 50,401 rows × 300 columns, of which GridSage uses Germany's national columns.

| Column used | Meaning |
|---|---|
| `DE_load_actual_entsoe_transparency` | Total electricity demand (load), MW |
| `DE_load_forecast_entsoe_transparency` | ENTSO-E's official day-ahead load forecast (the benchmark) |
| `DE_solar_generation_actual` | Solar generation, MW |
| `DE_wind_generation_actual` (+ onshore / offshore) | Wind generation, MW |
| `DE_LU_price_day_ahead` | Day-ahead price, DE-LU bidding zone, EUR/MWh (**from 30 Sep 2018 only**) |

**Cleaning rules** (`src/preprocessing/clean_opsd.py`; the raw file is never changed):

| # | Rule | Affected | Why |
|---|---|---|---|
| 1 | Keep only the 7 German columns | 299 → 7 columns | Germany national scope |
| 2 | Drop the first row (2014-12-31 23:00 UTC) | 1 row | Empty in every kept column |
| 3 | Remove solar above 50 MW at night (22:00–03:59 Berlin time) | **2 values** (1,716 MW on 18 May 2019) | Physically impossible. Left empty and flagged, **not** filled. |
| 4 | Fill only gaps of 3 hours or less (linear) | 2 wind hours | Longer gaps stay empty, so no daily cycle is invented |
| 5 | Nothing else | — | No outlier removal. Negative prices (484 hours) are real market outcomes. |

Every changed cell has a flag column (`flag_solar_masked`, `flag_filled_*`), so any analysis can include or exclude altered hours.

**Pitfalls handled**
- **Time zones:** the data is in UTC; analysis uses **Europe/Berlin** local time.
- **Short and long days:** clock-change days have 23 or 25 hours, and the first and last days are partial. Daily figures use complete days only.
- **Price coverage:** prices exist only from Sep 2018.
- **"Wind + solar vs demand"** is not the full renewable share, because hydro and biomass are not in the data.

Details: [docs/dataset_documentation.md](docs/dataset_documentation.md), [docs/cleaning_methodology.md](docs/cleaning_methodology.md).

---

## 7. The database

A **SQL Server** star schema (LocalDB for development), built and loaded by scripts.

```mermaid
erDiagram
    DATASET_METADATA ||--o{ FACT_ENERGY_HOURLY : "describes"
    DIM_DATE ||--o{ FACT_ENERGY_HOURLY : "local date"
    FACT_ENERGY_HOURLY ||--o{ FORECAST_BACKTEST_HOURLY : "actual vs predicted"
    FACT_ENERGY_HOURLY ||--|| ANOMALY_HOURLY_SCORE : "expected load, z-score"
    FACT_ENERGY_HOURLY ||--o{ ANOMALY_EVENT : "unusual periods"
```

| Table | Grain | Rows |
|---|---|---|
| `dataset_metadata` | One per source file (version, SHA-256, licence status, coverage) | 1 |
| `dim_date` | One per Berlin local date (year, quarter, month, weekday, weekend) | 2,101 |
| `fact_energy_hourly` | One per UTC hour: load, forecast, solar, wind, price, derived values, cleaning flags | 50,400 |
| `forecast_backtest_hourly` | One per hour × model × test period | 168,665 |
| `anomaly_hourly_score` | One per hour: expected load, residual, robust z-score, flag | 50,400 |
| `anomaly_event` | One per detected event, with method, size and calendar context | 205 |

**Design choices**
- **UTC is the primary key**, because local time repeats an hour in autumn.
- **Local date is the calendar key**, so daily figures match German days.
- **Measures are nullable.** Missing values are never replaced with zeros.

**Views:**
- `vw_daily_energy`, with an `is_complete_day` flag
- `vw_monthly_energy` (complete days only)
- `vw_hourly_profile`
- `vw_entsoe_forecast_error`
- `vw_forecast_accuracy_monthly`
- `vw_anomaly_daily`

**Nine analytical queries** in `sql/analytical_queries/001_core_analyses.sql`:
- top demand days (`RANK`)
- weekday vs weekend
- a 7-day rolling average
- month-on-month and year-on-year change (`LAG`)
- the hourly profile
- wind + solar share
- forecast accuracy
- negative-price hours
- a cleaning audit

**22 reconciliation checks** (`src/database/validate_load.py`) compare the database with Python and with the raw CSV: counts, sums, extremes, flags, annual means, daily and monthly views, and time-zone offsets.

Details: [docs/database_design.md](docs/database_design.md).

---

## 8. Statistical analysis

`notebooks/03_exploratory_analysis.ipynb`. Findings in [docs/eda_findings.md](docs/eda_findings.md).

| Analysis | Method | Result |
|---|---|---|
| Distributions | Percentiles, skew | Load 40–71 GW (5th–95th percentile). Wind strongly right-skewed. Solar near zero half the time. |
| Seasonality | Averages by hour, weekday, month | Daily, weekly and yearly cycles (see [Key findings](#3-key-findings)) |
| Weekend effect | **Paired** weekend vs weekdays of the same week; t-test, Wilcoxon, bootstrap CI | −18.2% (CI −18.6 to −17.8%), lower in 99% of 299 weeks |
| Drivers of price | **Spearman** rank correlation | Residual load 0.82, total load 0.54, wind −0.33 |
| Predictability | Autocorrelation | Lag 24 h: 0.76; lag 168 h (same hour last week): **0.91** |
| Yearly KPIs | Consumption, peak, load factor, wind + solar share, minimum residual load, negative-price hours, ENTSO-E error | `docs/kpis_by_year.csv` |

---

## 9. Forecasting

**The task:** forecast all 24 hours of tomorrow (local day D).

**The strict rule:** only demand known up to the **end of the day before yesterday (D-2)** may be used. That's stricter than the official forecast. A leakage test hides all later data and confirms the model's inputs don't change, including on both clock-change days.

| Fold | Train | Test | Purpose |
|---|---|---|---|
| Validation | 2015–2017 | 2018 | Choose model settings |
| **Test** | 2015–2018 | **2019** | Main result, a year never seen |
| COVID-19 period | 2015–2019 | Jan–Sep 2020 | An unusual year |

**Inputs:**
- **Calendar:** hour, weekday, month, season, national holidays, bridge days, the Christmas period.
- **Past demand:** the same hour 2, 3, 4, 5, 6, 7 and 14 days earlier, the last fully known day, and a 4-week average.

**Not used:** weather.

| Model (MAPE %, identical hours) | 2018 | **2019** | 2020 Jan–Sep |
|---|---|---|---|
| **Gradient boosting (GridSage)** | 2.66 | **2.34** | **2.51** |
| Hybrid: ENTSO-E + correction | 2.39 | 2.31 | 2.79 |
| ENTSO-E official forecast | 2.78 | 3.52 | 2.81 |
| Linear (ridge) | 2.94 | 2.74 | 3.13 |
| Same hour last week | 4.61 | 4.74 | 4.30 |
| Average same hour, last 4 weeks | 4.63 | 5.09 | 4.75 |
| Same hour 2 days ago | 13.34 | 13.58 | 12.88 |

**Read with care**
- **ENTSO-E's 2019 forecast** ran about **1.3 GW low on average**. That explains much of the gap.
- **Holidays:** our model is weaker on holidays (about 4.2% error vs about 2.3% on normal days).
- **The hybrid model** needs ENTSO-E's forecast as an input, so it is not independent.

Details: [docs/forecasting_methodology.md](docs/forecasting_methodology.md), `notebooks/04_forecasting.ipynb`.

---

## 10. Anomaly detection

| Method | How it works | Threshold |
|---|---|---|
| **Hourly demand vs expected** | A gradient-boosting model predicts each hour. It is trained **leave-one-year-out**, so it never learns the year it checks. Robust z = residual ÷ (1.4826 × MAD). | \|z\| ≥ 4 |
| **Whole day vs expected** | Daily residual as % of expected | \|z\| ≥ 3.5 |
| **Unusual daily shape** | IsolationForest on each day's 24-hour load curve | ~1% of days |
| **Data quality** | Stuck values (same value ≥ 4 h); implausible hour-to-hour jumps | rule-based |

**Calendar context:** each event is checked against known calendar events and tagged with any that match:
- national and regional holidays (Corpus Christi, All Saints', Epiphany, Assumption, Reformation Day)
- the Easter weekend and bridge days
- the Christmas period and clock-change days
- the COVID-19 restriction period

Events one week after a holiday are labelled as a **model artefact**, because the model uses last week's demand as an input.

**Results:** 49,728 hours were scored. The first 4 weeks are a warm-up with no history yet.

| Method | Events | With known context |
|---|---|---|
| Hourly demand vs expected | 110 | 53% |
| Whole day vs expected | 28 | 64% |
| Unusual daily shape | 21 | 48% |
| Data quality | 46 (4 stuck, 42 jumps) | 28% |

**Notable events**
- **Regional holidays:** Corpus Christi appears every year, with demand 13–18% lower than expected.
- **A suspected data problem on 21–22 Sep 2015:** an 11 GW drop and recovery, flagged by three methods.
- **Stuck sensor values:** short runs in offshore wind (Jan 2015) and a night-time solar reading (Aug 2019).

**Sensitivity test:** synthetic spikes and dips were added to normal hours. This table shows the share caught at the threshold used (z ≥ 4).

| Change size | 3% | 5% | 8% | 12% | 15% |
|---|---|---|---|---|---|
| Caught | 0% | 6% | 27% | **72%** | **89%** |

Details: [docs/anomaly_methodology.md](docs/anomaly_methodology.md), `notebooks/05_anomaly_detection.ipynb`.

---

## 11. The AI Energy Analyst

The analyst uses Claude (`claude-opus-5-5`) to answer plain-English questions. It can **only** use nine fixed, read-only data tools. It never writes SQL or code.

| Tool | Returns |
|---|---|
| Day summary | Load, wind, solar, price, actual vs expected, and anomalies for one day |
| Period statistics | Averages, peaks, consumption, wind + solar share and prices for a date range |
| Period comparison | Period A vs period B |
| Hourly profile | Average demand by hour, weekday vs weekend |
| Yearly figures | Yearly KPIs |
| Forecast accuracy | Back-test error by model, overall or by month |
| Unusual events | Anomaly events with calendar context |
| Top days | Highest or lowest days by a metric |
| Dataset facts | Source, coverage, units, licence and limitations |

**Guardrails**
- **Lookups and arguments:** strict JSON schemas, and every argument is validated (date range, allowed values).
- **Grounding:** every number must come from a lookup. Questions outside the data are declined (other countries, after Sep 2020, weather).
- **Limits:**
  - at most 8 lookup rounds per question
  - questions up to 1,000 characters
  - 10 questions per minute on the API
  - a daily question cap in the Streamlit tool
- **Transparency:** each answer lists the lookups behind it.
- **Resilience:** Claude's server-side refusal fallback is enabled, and errors produce friendly messages, never crashes.

**Status:** the analyst is built and tested with a scripted model client (19 tests), and every data tool is cross-checked against SQL. Live-model evaluation (`tests/eval_analyst_live.py`) needs an Anthropic API key and has not been run yet.

Details: [docs/ai_analyst.md](docs/ai_analyst.md).

---

## 12. Architecture

```mermaid
flowchart TB
    subgraph Offline["Data pipeline (Python, run locally)"]
        P1[Ingest + clean] --> P2[(SQL Server)]
        P1 --> P3[Forecast + anomalies]
        P3 --> P2
        P3 --> P4[export_web_json.py]
    end
    subgraph Web["Website (static, Netlify)"]
        W1[React + TypeScript<br/>Recharts, Tailwind] --> W2[(JSON data files<br/>1.4 MB)]
    end
    subgraph Auth["Supabase"]
        S1[Email + password auth<br/>demo account]
    end
    subgraph API["FastAPI (optional)"]
        A1[REST endpoints] --> A2[9 read-only tools]
        A1 --> A3[Claude API]
    end
    P4 --> W2
    W1 -- sign in --> S1
    W1 -- "/ask (when VITE_API_URL is set)" --> A1
```

| Part | Holds | Why it is separate |
|---|---|---|
| **Pipeline** (`src/`, `sql/`, `notebooks/`) | Ingestion, cleaning, database, analysis, models | Heavy work runs once, offline. The results are verified before publishing. |
| **Snapshot** (`data/app`, `web/public/data`) | Compact Parquet and JSON | The website needs no database and no server, so it's fast and free to host. |
| **Website** (`web/`) | React pages, charts, sign-in | Static files on Netlify; redeployed on every push. |
| **API** (`api/`) | Data endpoints + the AI analyst | Keeps the Anthropic key on a server, never in the browser. |
| **Streamlit tool** (`app/`) | The earlier internal dashboard | Useful for quick local analysis. |

---

## 13. Security and privacy

| Area | What is in place |
|---|---|
| **Sign-in** | Supabase Auth (email + password). Dashboard pages redirect signed-out visitors to sign-in. Sign-up is disabled, so only the demo account and accounts the owner creates can sign in. |
| **Keys** | The Supabase **publishable** key is designed to be public. The **secret** key is never used in the website. The Anthropic key lives only on the API server, never in the browser. |
| **Secrets in git** | `.env` and `web/.env` are git-ignored. The repo is private. |
| **AI safety** | Read-only tools only, with no model-generated SQL. Schema-validated arguments. Rate and round limits. |
| **CORS** | The API answers browsers only from the listed website addresses. |
| **Data files** | Sign-in protects the pages. The pre-computed JSON files remain downloadable by anyone who knows their address, which is acceptable for this public dataset. |
| **Demo account** | Its password is visible to visitors by design (the demo button), so it has no special rights and must not be reused elsewhere. |

---

## 14. Testing and quality checks

| Check | What it covers | Result |
|---|---|---|
| **Raw data integrity** | SHA-256 of the download vs the published checksum | ✅ match |
| **Cleaning validation** (notebook 02) | Only flagged cells differ from the raw file; annual means unchanged | ✅ |
| **Database reconciliation** (`validate_load.py`) | Counts, sums, extremes, flags, annual means vs raw CSV, daily/monthly views vs pandas, time-zone offsets | ✅ **22 / 22** |
| **Forecast leakage test** (`check_no_leakage.py`) | Inputs unchanged when data after D-2 is hidden (6 days, including both clock changes and a holiday) | ✅ **6 / 6** |
| **Forecast and anomaly loads** | SQL MAPE vs results file; anomaly counts and residuals vs fact table | ✅ 2 + 3 |
| **AI analyst** (`test_analyst.py`) | Tool loop with a scripted model client; argument validation; tool numbers vs SQL | ✅ **19 / 19** |
| **API** (`test_api.py`) | Every endpoint, 422 on bad input, 503 without a key, CORS | ✅ **15 / 15** |
| **Website data** (`test_web_data.py`) | JSON vs verified outputs; 2019 MAPE recomputed from hourly values | ✅ **14 / 14** |
| **Streamlit pages** (`test_app_pages.py`) | Every page and key filters, headless | ✅ **12 / 12** |
| **Website build** | Strict TypeScript type-check and production build | ✅ |
| **Browser tests** (Playwright, `web/e2e/`) | Sign-in page, demo account, every page and its charts, headline numbers, table view, filters, week picker, anomaly events, theme toggle, 404, phone layout | ✅ **20 / 20** |
| **Accessibility** (axe-core) | WCAG 2.1 A and AA on every page, in dark and light mode | ✅ 0 violations |
| **Dependency scans** | `pip-audit` (Python) and `npm audit` (website, high severity and above) | ✅ |
| **Live site** | Demo sign-in, real sign-in, wrong password, sign-out, protected pages, every page loads with zero browser errors | ✅ |

### Continuous integration

Every push and pull request runs [`.github/workflows/ci.yml`](.github/workflows/ci.yml) on GitHub Actions, in four parallel jobs:

| Job | Steps |
|---|---|
| **Python** | Install `requirements.txt` → data, API, AI analyst and Streamlit tests → `pip-audit` |
| **API (Render build)** | Install only `requirements-api.txt`, exactly as Render does → API tests → `pip-audit` |
| **Website** | `npm ci` → `npm audit` → strict type-check and production build |
| **Browser tests** | Build and serve the site → Playwright on desktop and phone Chromium → axe accessibility scans. The test report is uploaded if anything fails. |

The browser tests build the site with sign-in switched off, so CI never touches the real Supabase project and needs no secrets. The SQL cross-check in `test_analyst.py` is skipped on CI, where there is no SQL Server; it runs locally.

---

## 15. Run it on your computer

**You need:** Python 3.12, Node.js 22+, and SQL Server (LocalDB) for the database steps. Commands are for Windows PowerShell.

### 1. Get the code and the Python environment

```bash
git clone https://github.com/gademeghana20/GridSageAI.git
cd GridSageAI
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

### 2. Run the website

```bash
cd web
copy .env.example .env      # fill in the Supabase values (see Settings), or leave empty for local use
npm install
npm run dev                 # http://localhost:5173
```

Without Supabase settings, the sign-in page says sign-in isn't set up, and **Use demo account** opens the dashboard directly.

### 3. Run the API and AI analyst (optional)

```bash
copy .env.example .env      # add ANTHROPIC_API_KEY
uvicorn api.main:app --port 8100           # docs: http://127.0.0.1:8100/docs
```
Then set `VITE_API_URL=http://127.0.0.1:8100` in `web/.env` and restart the website.

### 4. Rebuild everything from the raw data (optional)

```bash
python src/ingestion/download_opsd.py
python src/preprocessing/clean_opsd.py
python src/database/load_gridsage.py
sqlcmd -S "(localdb)\MSSQLLocalDB" -d GridSage -E -C -i sql/views/001_views.sql
python src/database/validate_load.py
python src/forecasting/check_no_leakage.py
python src/forecasting/run_backtest.py
python src/database/load_forecasts.py
python src/anomaly/detect.py
python src/database/load_anomalies.py
python src/app_data/build_snapshot.py
python src/app_data/export_web_json.py
```

### 5. Run the tests

```bash
python tests/test_web_data.py
python tests/test_api.py
python tests/test_analyst.py
python tests/test_app_pages.py
python tests/eval_analyst_live.py    # LIVE model check: costs money, needs ANTHROPIC_API_KEY

cd web
npx playwright install chromium     # once; or use installed Edge: $env:E2E_BROWSER="msedge"
npx playwright test                 # browser + accessibility tests
```

### Streamlit tool (optional)

```bash
streamlit run app/streamlit_app.py --server.port 8601
```

---

## 16. Settings reference

**Website** (`web/.env` locally, or environment variables in Netlify; built into the site):

| Setting | What it does |
|---|---|
| `VITE_SUPABASE_URL` | Supabase project address |
| `VITE_SUPABASE_ANON_KEY` | Supabase **publishable** key (public by design) |
| `VITE_DEMO_EMAIL` / `VITE_DEMO_PASSWORD` | Demo account used by the **Use demo account** button |
| `VITE_API_URL` | Address of the FastAPI service. When set, the AI Analyst page goes live. |

**API and pipeline** (`.env` in the project root):

| Setting | What it does | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | **Secret.** Enables the AI analyst. | none |
| `GRIDSAGE_CORS_ORIGINS` | Website addresses allowed to call the API | `http://localhost:5173,http://localhost:4173` |
| `GRIDSAGE_ASK_LIMIT_PER_MIN` | AI questions per minute on the API, across all visitors | 10 |
| `GRIDSAGE_DAILY_AI_LIMIT` | AI questions per day on the API and in the Streamlit tool (0 turns the AI off) | 100 |
| `GRIDSAGE_CORS_ORIGINS` | Websites allowed to call the API from a browser (comma-separated) | localhost 5173 and 4173 |
| `GRIDSAGE_DATA_DIR` | Where the data snapshot is read from | `data/app` |
| `GRIDSAGE_SERVER` | SQL Server instance for the database scripts | `(localdb)\MSSQLLocalDB` |

---

## 17. Deploying it

The live site runs on two free services:

- **Website:** **Netlify**, building the `web` folder (settings in `netlify.toml`). Every push to `main` redeploys.
- **Sign-in:** a **Supabase** project with email authentication. Sign-up is disabled, and there is one demo user.


The AI analyst API is **ready to host but not deployed**, because every answer costs Anthropic API credit. A Render Blueprint (`render.yaml`) sets it up in one click: it installs only `requirements-api.txt`, allows calls only from the Netlify site, and caps AI questions per minute and per day. The Anthropic key would live only in Render's settings.

**[docs/deployment.md](docs/deployment.md)** is a click-by-click guide. It covers:
- creating the Supabase project and the demo user
- the Netlify environment variables
- making the Netlify project **public** (Netlify projects start private)
- setting the Supabase Site URL
- hosting the API on Render and connecting it to the website (optional, paid AI usage)

---

## 18. Project layout

```
GridSageAI/
├─ src/
│  ├─ ingestion/         Download + checksum
│  ├─ preprocessing/     Cleaning with change flags
│  ├─ database/          SQL load, validation, forecast/anomaly loads
│  ├─ forecasting/       Features, back-test, leakage check
│  ├─ anomaly/           Anomaly detection + calendar context
│  ├─ analyst/           AI analyst + 9 read-only tools
│  └─ app_data/          Snapshot + website JSON export
├─ sql/                  Schema, views, 9 analytical queries
├─ notebooks/            01 profiling · 02 cleaning · 03 EDA · 04 forecasting · 05 anomalies
├─ api/                  FastAPI service
├─ web/                  React website (pages, components, data loaders, auth; e2e/ browser tests)
├─ app/                  Streamlit analysis tool
├─ tests/                Data, API, analyst and dashboard tests
├─ data/app/             Verified Parquet snapshot (raw and processed data are not committed)
├─ docs/                 Methodology for every step, screenshots, deployment guide
├─ .github/workflows/    CI: tests, dependency scans, build, browser tests
├─ netlify.toml          Website build settings
├─ render.yaml           API hosting settings (Render Blueprint)
└─ requirements-api.txt  The API's runtime dependencies only (used by Render)
```

---

## 19. API reference

Interactive docs at `http://127.0.0.1:8100/docs` when the API runs.

| Method | Path | Returns |
|---|---|---|
| GET | `/health` | Status and whether the AI analyst is configured |
| GET | `/dataset` | Source, coverage, units, licence status, limitations |
| GET | `/day/{YYYY-MM-DD}` | One day: load, wind, solar, price, actual vs expected, anomalies |
| GET | `/period?start_date&end_date` | Aggregates for a date range |
| GET | `/compare?a_start&a_end&b_start&b_end` | Period A vs period B |
| GET | `/profile?start_date&end_date` | Average load by hour, weekday and weekend |
| GET | `/kpis?year` | Yearly KPIs |
| GET | `/forecast/accuracy?test_period&month` | Forecast back-test metrics |
| GET | `/anomalies?start_date&end_date&method&only_unexplained` | Anomaly events |
| GET | `/top-days?metric&order&year&n` | Ranked days |
| POST | `/ask` `{"question": "...", "history": [...]}` | AI answer, the lookups used, token usage |

Invalid input returns **422** with a readable message. `/ask` returns **503** without an API key and **429** when the rate limit is reached.

---

## 20. Known limits, and what was left out on purpose

**Limits you should know about**

- **The data is historical**, Germany as a whole, 2015 to Sep 2020. There are no regions, sectors or live feed.
- **No weather data.** That limits forecast accuracy and leaves some anomalies unexplained (for example cold spells).
- **Regional and school holidays are not modelled.** They show up as anomalies instead, which is useful, but it means the forecast misses them.
- **Prices cover only about two years** (from Sep 2018).
- **The AI analyst is not connected on the live site.** It needs the API hosted with an Anthropic key. Live-model answers haven't been evaluated yet.
- **Sign-in protects the pages, not the data files.** The JSON files can be fetched directly. That's fine for a public dataset, but not suitable for private data.
- **Results are back-tests on history**, not forecasts of the future.

**Left out on purpose**

- **Free-form SQL for the AI.** Fixed tools are safer and every answer can be checked.
- **Self sign-up.** It isn't needed for a portfolio demo, and it keeps the user list clean.
- **Filling long data gaps.** It would invent values, so long gaps stay empty and are documented.

---

## 21. Data source, credits and licence

**Data:** original source is the **ENTSO-E Transparency Platform**. Data package: Open Power System Data. 2020. *Data Package Time series.* Version 2020-10-06. <https://doi.org/10.25832/time_series/2020-10-06>. (Primary data from various sources, for a complete list see URL.)

- The data is re-used under the ENTSO-E Transparency Platform terms (June 2015 version reviewed), with source attribution and no endorsement implied. See [docs/dataset_documentation.md](docs/dataset_documentation.md).
- This is an independent, non-commercial portfolio project, **not affiliated with or endorsed by ENTSO-E, its members or OPSD**.

**Code licence:** [MIT](LICENSE). Free to use, copy and change, as long as the licence notice stays. The MIT licence covers the code in this repository; the energy data remains subject to the ENTSO-E and OPSD terms above.

*The screenshots in this file are taken from the live website, signed in with the demo account.*
