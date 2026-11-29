# GridSage AI

Energy demand intelligence for Germany's national electricity grid. The project covers hourly data from 2015 to September 2020: cleaning, a SQL Server database, statistical analysis, day-ahead forecasting, anomaly detection, a professional **React + TypeScript website**, a read-only REST API and an AI Energy Analyst (Claude) that answers questions using only fixed, read-only data tools.

All results are historical back-tests on public data. Nothing here is a live forecast.

## Highlights
- **Data:** Open Power System Data (OPSD) time series, version 2020-10-06; original source ENTSO-E Transparency Platform. The raw file is checked against the published SHA-256 checksum. It is re-used under the ENTSO-E Transparency Platform terms, with attribution (see `docs/dataset_documentation.md`). This project is not affiliated with or endorsed by ENTSO-E or OPSD.
- **Database:** SQL Server (LocalDB) star schema with analytical views. 22 reconciliation checks run against Python and the raw file.
- **Analysis:** three demand cycles, and weekends about 18% lower than weekdays (paired test, 299 weeks). Price tracks residual load (ρ = 0.82).
- **Forecasting:** gradient boosting under a strict information rule (no data after day D-2, verified by a leakage check). MAPE 2.34% in 2019, against 3.52% for the official ENTSO-E day-ahead forecast. The context and limitations are in `docs/forecasting_methodology.md`.
- **Anomalies:** a leave-one-year-out expected-load model with robust z-scores, plus IsolationForest and data-quality rules. 0.71% of hours are flagged, and regional holidays are the most common explanation.
- **Website:** React 18 + TypeScript, Vite, Tailwind CSS and Recharts. Six pages: Overview, Demand patterns, Forecasting, Anomalies, AI Analyst and Methodology. Light and dark themes, a table view for every chart, and a mobile layout. It is a static site built from pre-computed, test-verified JSON. See `docs/web_app.md`.
- **AI Energy Analyst:** Claude (`claude-opus-5-5`) answers questions by calling 9 fixed, read-only tools. It never writes SQL, every number comes from a lookup, and every lookup is shown with the answer. See `docs/ai_analyst.md`.

## Project layout
```
src/ingestion      download + checksum          src/preprocessing  cleaning
src/database       SQL load + validation        src/forecasting    features, back-test, leakage check
src/anomaly        anomaly detection            src/app_data       snapshot + website JSON export
src/analyst        AI analyst + read-only tools api/               FastAPI service
sql/               schema, views, analytical queries
notebooks/         01 profiling, 02 cleaning, 03 EDA, 04 forecasting, 05 anomalies
web/               React website (main UI)      app/               Streamlit internal tool
tests/             data, API, analyst and dashboard tests
docs/              dataset, cleaning, database, EDA, forecasting, anomaly and dashboard docs
```

## Local setup
```
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

## Rebuild everything
```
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

## Website (React)
```
cd web
npm install
npm run dev                           # http://localhost:5173
npm run build                         # strict type-check + production build
```

## Streamlit internal tool
```
streamlit run app/streamlit_app.py --server.port 8601
python tests/test_app_pages.py        # headless smoke test of every page
```

## API and AI analyst
```
uvicorn api.main:app --port 8100      # docs at http://127.0.0.1:8100/docs
python tests/test_api.py              # endpoint tests
python tests/test_analyst.py          # AI loop with a fake client + SQL cross-checks (no paid calls)
python tests/eval_analyst_live.py     # LIVE model check - costs money, needs ANTHROPIC_API_KEY
```
Put `ANTHROPIC_API_KEY` in `.env` (see `.env.example`) or in the environment. Without it, everything except the AI answers still works.
Neither the website nor the Streamlit tool needs the database at runtime. They read committed files (`web/public/data`, `data/app`). Deployment guide: `docs/deployment.md`.

## Limitations
- Historical data (2015 – Sep 2020) for Germany as a whole; not live.
- No weather data; regional and school holidays are not modelled.
- The AI analyst is tested with a scripted model client; live-model evaluation is pending.