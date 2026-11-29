# GridSage AI — Energy Demand Intelligence

**An end-to-end analytics project on Germany's national power grid.** Six years of hourly data (50,400 hours, 2015 – Sep 2020) are turned into demand patterns, day-ahead forecasts, anomaly alerts and an AI analyst, all presented in an interactive web dashboard.

### 🔴 Live demo: **[gridsageai-w7x9.netlify.app](https://gridsageai-w7x9.netlify.app)**
Click **Use demo account** on the sign-in page to explore.

![GridSage AI overview](docs/images/overview.png)

**Built with:** Python · SQL Server · pandas · scikit-learn · statsmodels · FastAPI · Claude API · React · TypeScript · Tailwind CSS · Recharts

---

## Key results

| | Finding |
|---|---|
| ⚡ **Demand** | Germany used **490 TWh** in 2019. The peak was **77.5 GW**, on 13 Dec 2017. |
| 📅 **Patterns** | Demand follows three cycles: daily (peaks around 11:00), weekly (weekends about **18% lower**, in 99% of weeks) and yearly (February highest, May lowest). |
| 🌬️ **Renewables** | Wind + solar grew from **23%** of demand (2015) to **39%** (Jan–Sep 2020). |
| 💶 **Prices** | Day-ahead prices follow *residual* load (load − wind − solar), rank correlation **0.82**, far more than total load (0.54). |
| 📈 **Forecasting** | The gradient-boosting model reached **2.34% MAPE** on the unseen 2019 test year, against **3.52%** for the official ENTSO-E forecast. Much of that gap comes from the official forecast running ~1.3 GW low that year; in 2018 the two were close (2.66% vs 2.78%). |
| 🚨 **Anomalies** | **353 unusual hours** (0.71%) were detected. 55% of demand events match a calendar event, most often regional holidays such as Corpus Christi. |

All figures are observed historical data. Relationships shown are associations, not proven causes.

---

## Screenshots

**Sign-in page**

![Sign-in page](docs/images/signin.png)

| Demand patterns | Forecasting |
|---|---|
| ![Demand patterns](docs/images/patterns.png) | ![Forecasting](docs/images/forecasting.png) |
| **Anomaly detection** | **About** |
| ![Anomalies](docs/images/anomalies.png) | ![About](docs/images/about.png) |

| Light mode | Mobile |
|---|---|
| ![Light mode](docs/images/overview-light.png) | <img src="docs/images/mobile.png" alt="Mobile" width="260"> |

---

## What the project covers

1. **Data ingestion.** The hourly OPSD time series is downloaded and verified against its published SHA-256 checksum.
2. **Data cleaning.** Germany's 7 relevant columns are kept and impossible night-time solar values removed. Only short gaps (≤ 3 h) are filled, and every change is flagged. Clock-change days are handled correctly.
3. **SQL database.** A SQL Server star schema (hourly fact table, date dimension, metadata) with analytical views and T-SQL queries using window functions (`LAG`, `RANK`, rolling averages). **22 reconciliation checks** compare it with Python and the raw file.
4. **Statistical analysis.**
   - distributions and seasonality
   - a paired weekday/weekend test (299 weeks)
   - Spearman correlations and autocorrelation
   - yearly KPIs
5. **Forecasting.** Day-ahead hourly load forecasts under a strict rule: only data up to the day before yesterday may be used, which a leakage test enforces.
   - **Models:** baselines, ridge regression and gradient boosting.
   - **Benchmark:** the official ENTSO-E forecast.
   - **Testing:** chronological train/validation/test years.
6. **Anomaly detection.**
   - **Methods:** a leave-one-year-out expected-load model with robust z-scores, plus IsolationForest on daily load shapes and data-quality rules.
   - **Context:** each event is tagged with calendar context (holidays, clock changes).
   - **Sensitivity:** measured by injecting synthetic anomalies.
7. **AI Energy Analyst.** Claude answers plain-English questions by calling **9 fixed, read-only data tools**. It never writes SQL, every number comes from a lookup, and each answer lists the data it used.
8. **Web dashboard.** A React + TypeScript site with Supabase sign-in (demo account) and six sections (Overview, Demand patterns, Forecasting, Anomalies, AI Analyst, About), interactive charts, table views, light and dark themes, and a mobile layout.

## Architecture

```mermaid
flowchart LR
    A[OPSD / ENTSO-E<br/>hourly CSV] --> B[Ingest + checksum]
    B --> C[Clean + flag]
    C --> D[(SQL Server<br/>star schema + views)]
    C --> E[Analysis &<br/>forecasting &<br/>anomaly detection]
    E --> D
    E --> F[Verified JSON<br/>snapshot]
    F --> G[React website]
    F --> H[FastAPI]
    H --> I[Claude AI analyst<br/>9 read-only tools]
    I --> G
```

## Validation

| Check | Result |
|---|---|
| Raw data integrity | SHA-256 matches the published checksum |
| Database vs Python and raw CSV | 22 / 22 reconciliation checks pass |
| Forecast leakage test | Features are unchanged when future data is hidden (6 / 6 days, incl. clock changes) |
| Website data vs source | 14 / 14 checks (KPIs, 2019 MAPE recomputed from hourly values) |
| Automated tests | AI analyst 19 · API 15 · dashboard 12 |

## Tech stack

| Area | Tools |
|---|---|
| Data & statistics | Python 3.12, pandas, NumPy, SciPy, statsmodels, Jupyter |
| Database | SQL Server, T-SQL views and window functions, pyodbc |
| Machine learning | scikit-learn (gradient boosting, ridge, IsolationForest) |
| AI | Claude API (tool use with strict schemas) |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| Authentication | Supabase Auth (email + password, demo account) |

## Project structure

```
src/ingestion       download + checksum            src/preprocessing  cleaning
src/database        SQL load + validation          src/forecasting    features, back-test, leakage check
src/anomaly         anomaly detection              src/analyst        AI analyst + read-only tools
src/app_data        data snapshot + website JSON   api/               FastAPI service
sql/                schema, views, analytical queries
notebooks/          01 profiling · 02 cleaning · 03 EDA · 04 forecasting · 05 anomalies
web/                React website                  app/               Streamlit analysis app
tests/              data, API, analyst and dashboard tests
docs/               methodology for every step
```

## Run it locally

```bash
# Python environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Website
cd web
npm install
npm run dev                          # http://localhost:5173

# API + AI analyst (optional; needs ANTHROPIC_API_KEY in .env)
uvicorn api.main:app --port 8100
```

<details>
<summary>Rebuild the full pipeline from raw data</summary>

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
python tests/test_web_data.py
```
</details>

## Documentation
[Dataset](docs/dataset_documentation.md) · [Cleaning](docs/cleaning_methodology.md) · [Database](docs/database_design.md) · [EDA findings](docs/eda_findings.md) · [Forecasting](docs/forecasting_methodology.md) · [Anomalies](docs/anomaly_methodology.md) · [AI analyst](docs/ai_analyst.md) · [Website](docs/web_app.md) · [Deployment](docs/deployment.md)

## Limitations
- Historical data (2015 – Sep 2020) for Germany as a whole; not live.
- "Wind + solar vs demand" is not the full renewable share (hydro and biomass are excluded).
- No weather data; regional and school holidays are not modelled.
- Day-ahead prices exist only from 30 Sep 2018.

## Data source and credits
Original source: **ENTSO-E Transparency Platform**. Data package: Open Power System Data. 2020. *Data Package Time series.* Version 2020-10-06. https://doi.org/10.25832/time_series/2020-10-06. This is an independent, non-commercial portfolio project, not affiliated with or endorsed by ENTSO-E or OPSD.
