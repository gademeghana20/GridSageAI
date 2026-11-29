"""GridSage AI - Streamlit dashboard entry point.

Run locally from the repo root:  streamlit run app/streamlit_app.py --server.port 8601
Reads only the file snapshot in data/app (build: python src/app_data/build_snapshot.py).
"""
import streamlit as st

st.set_page_config(page_title="GridSage AI", page_icon=":material/bolt:", layout="wide")

pages = [
    st.Page("page_overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("page_patterns.py", url_path="patterns", title="Demand patterns", icon=":material/insights:"),
    st.Page("page_forecasting.py", url_path="forecasting", title="Forecasting", icon=":material/trending_up:"),
    st.Page("page_anomalies.py", url_path="anomalies", title="Anomalies", icon=":material/warning:"),
    st.Page("page_analyst.py", url_path="ask", title="Ask the analyst", icon=":material/chat:"),
    st.Page("page_about.py", url_path="about", title="Data & methods", icon=":material/info:"),
]
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("**GridSage AI**  \nEnergy demand intelligence - Germany, hourly, 2015 to Sep 2020")
    st.caption("Historical analysis, not live data. **Data source: ENTSO-E Transparency Platform**, via Open Power "
               "System Data (2020), Time series v2020-10-06, doi:10.25832/time_series/2020-10-06. "
               "Independent project, not affiliated with or endorsed by ENTSO-E or OPSD.")

nav.run()
