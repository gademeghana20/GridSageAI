# Streamlit dashboard (Phase 7)

## Run
```
python src/app_data/build_snapshot.py                     # once, after the pipeline
streamlit run app/streamlit_app.py --server.port 8601     # http://localhost:8601
python tests/test_app_pages.py                            # 10 headless checks (all pages + filter interactions)
```

## Architecture
- `src/app_data/build_snapshot.py` writes compact Parquet files and a `manifest.json` to `data/app/` (about 4.3 MB):
  - hourly and daily data
  - forecasts for 2019 and 2020, plus metrics
  - anomaly scores, events and the injection test
  - yearly KPIs
- The app reads only these files (`app/lib_data.py`, cached with `st.cache_data`). It never connects to SQL Server, so it can run on Streamlit Community Cloud or Render.
- `data/app/` is **git-ignored** until the data licence is confirmed. Phase 9 decides how the snapshot reaches the hosted app.
- Charts use Altair (installed with Streamlit). The shared theme is in `app/lib_charts.py`:
  - the validated default categorical palette in fixed order (blue = ours or weekday, orange = ENTSO-E or weekend)
  - one y-axis per chart
  - hover tooltips on every chart
- Light theme only for now (`.streamlit/config.toml`), because the palette is validated against a light surface.

## Pages
| Page (URL) | Content |
|---|---|
| Overview (`/`) | 2019 KPI tiles vs 2018; daily demand trend (7- and 28-day averages); wind+solar share by year; weekend effect by year; key findings |
| Demand patterns (`/patterns`) | year-range filter; typical day (weekday vs weekend); weekday averages; hour × month heatmap; price vs load and residual load (priced hours only) |
| Forecasting (`/forecasting`) | 2019 or 2020 test period; error by model; one-week actual vs forecast (choose week and up to 3 models); monthly error; limitations |
| Anomalies (`/anomalies`) | filters (method, years, context); events per quarter; event list (select a row to plot it, actual vs expected with flagged hours); detector sensitivity |
| Ask the analyst (`/ask`) | chat with the AI Energy Analyst; example questions; "Data used" panel under each answer; disabled with an explanation when no API key is configured (see `docs/ai_analyst.md`) |
| Data & methods (`/about`) | source, licence status, snapshot time, pipeline, limitations |

## Checks done
- `tests/test_app_pages.py`: every page runs without exceptions. It also tests filter cases:
  - the 2020 fold
  - 2015–2016 only, where no prices exist (the page shows an info box instead of a chart)
  - unexplained anomalies only
  - data-quality anomalies only
- Pages were rendered in headless Edge and inspected visually. That review led to these fixes:
  - page URLs
  - a clipped label
  - a misleading arrow on comparison tiles
  - anomaly table sorting (strength scores differ between methods)
  - empty cells showing "None"
