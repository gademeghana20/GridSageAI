import streamlit as st

from lib_data import manifest, require_snapshot

require_snapshot()
m = manifest()

st.title("Data & methods")

st.subheader("Data source")
st.markdown(f"""
- **Source:** {m.get('source', 'n/a')}
- **Link:** {m.get('source_url', 'n/a')}
- **Scope:** {m.get('scope', 'n/a')}
- **Coverage (UTC):** {' to '.join(m.get('coverage_utc', []))}
- **Licence status:** {m.get('license_status', 'n/a')}
- **Snapshot built:** {m.get('built_at_utc', 'n/a')}
""")

st.subheader("Sources and credits")
st.markdown("""
- **Original source of all data:** the **ENTSO-E Transparency Platform** (https://transparency.entsoe.eu). The values shown are re-used, cleaned and aggregated versions of data published there.
- **Data package used:** Open Power System Data. 2020. Data Package Time series. Version 2020-10-06. https://doi.org/10.25832/time_series/2020-10-06. (Primary data from various sources, for a complete list see URL).
- This is an independent, non-commercial portfolio project. It is **not affiliated with, sponsored or endorsed by ENTSO-E, its members or Open Power System Data**.
- ENTSO-E does not check the accuracy of Transparency Platform data. This project's cleaning, models and conclusions are its own and may contain errors.
- Copyright in the primary data may belong to the data owners (transmission system operators).
""")

st.subheader("Pipeline")
st.markdown("""
1. **Download & verify:** raw file checked against the published SHA-256 checksum.
2. **Cleaning:** 7 columns kept; 2 implausible night-time solar values removed (not replaced); only gaps of up to 3 hours filled (2 wind hours); every change flagged.
3. **Database:** SQL Server star schema (hourly fact, calendar dimension, metadata) with analytical views; 22 reconciliation checks against Python and the raw file.
4. **Analysis:** distributions, seasonality, a paired weekday/weekend test, correlations, autocorrelation, yearly KPIs.
5. **Forecasting:** chronological back-test (train up to the year before, test on an unseen year), strict information rule, leakage check, baselines vs gradient boosting vs the official forecast.
6. **Anomalies:** leave-one-year-out expected load with robust z-scores, daily-shape IsolationForest, data-quality rules, calendar context, injection test.
7. **This dashboard** reads a small file snapshot of those results (no live database).
""")

st.subheader("Important limitations")
st.markdown("""
- Historical data only (2015 to Sep 2020) for **Germany as a whole**; not live data.
- **Wind + solar vs demand** is not the full renewable share (hydro and biomass are not included).
- **Prices** exist only from 30 Sep 2018.
- No weather data is used; regional and school holidays are not modelled.
- Relationships shown are associations; for example, lower demand in spring 2020 coincides with COVID-19 restrictions, but this data cannot prove the cause.
- Detailed documentation lives in the project's `docs/` folder (dataset, cleaning, database, analysis, forecasting and anomaly methods).
""")
