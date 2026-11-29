import altair as alt
import pandas as pd
import streamlit as st

from lib_charts import BLUE, INK, INK2, MUTED, ORANGE, color_scale, show
from lib_data import load, require_snapshot

require_snapshot()
ev = load("anomaly_events").copy()
sc = load("anomaly_scores")
inj = load("anomaly_injection")

METHODS = {"demand_residual": "Hourly demand vs expected", "daily_residual": "Whole day vs expected",
           "daily_shape": "Unusual daily shape", "data_quality": "Data quality (stuck / jumps)"}
ev["Method"] = ev.method.map(METHODS)
ev["explained"] = ev.known_context != ""

st.title("Anomalies")
st.caption("Hours and days that differ strongly from what calendar and recent history predict. "
           "'Known context' lists calendar events on that date; context is not proof of cause.")

scored = sc.robust_z.notna()
c1, c2, c3 = st.columns(3)
c1.metric("Hours flagged", f"{int(sc.is_anomaly.sum())}", f"{sc.is_anomaly[scored].mean():.2%} of scored hours",
          delta_color="off", delta_arrow="off", border=True)
c2.metric("Events detected", f"{len(ev)}", "all methods", delta_color="off", delta_arrow="off", border=True)
dem = ev[ev.method.isin(["demand_residual", "daily_residual"])]
c3.metric("Demand events with known context", f"{dem.explained.mean():.0%}", "e.g. regional holidays",
          delta_color="off", delta_arrow="off", border=True)

f1, f2, f3 = st.columns([2, 1, 1])
methods = f1.multiselect("Method", list(METHODS), default=list(METHODS), format_func=METHODS.get)
years = sorted(ev.start_local.dt.year.unique())
yr = f2.select_slider("Years", options=years, value=(years[0], years[-1]))
ctx = f3.selectbox("Context", ["All", "With known context", "No explanation found"])
e = ev[ev.method.isin(methods) & ev.start_local.dt.year.between(*yr)]
if ctx != "All":
    e = e[e.explained == (ctx == "With known context")]

st.subheader("When anomalies happened")
q = e.assign(quarter=e.start_local.dt.to_period("Q").dt.to_timestamp(),
             context=e.explained.map({True: "With known context", False: "No explanation found"}))
q = q.groupby(["quarter", "context"]).size().rename("events").reset_index()
show(alt.Chart(q).mark_bar(size=14, stroke="white", strokeWidth=1).encode(
    x=alt.X("quarter:T", title=None, axis=alt.Axis(format="%Y", tickCount={"interval": "year", "step": 1})),
    y=alt.Y("events:Q", title="Events per quarter", stack="zero"),
    color=alt.Color("context:N", scale=color_scale(["With known context", "No explanation found"], [BLUE, MUTED])),
    order=alt.Order("context:N", sort="descending"),
    tooltip=[alt.Tooltip("quarter:T", format="%Y Q%q", title="Quarter"), "context:N", "events:Q"]), height=220)

st.subheader("Event list")
st.caption(f"{len(e)} events, in date order. Select a row to see that event on a chart. "
           "Strength (z) is comparable only within one method.")
tbl = e.sort_values("start_local").reset_index(drop=True)
view = tbl[["start_local", "Method", "direction", "n_hours", "detail", "known_context"]].copy()
view.insert(4, "vs_expected", tbl.mean_residual_pct.map(lambda v: "" if pd.isna(v) else f"{v:+.1f}%"))
view.insert(5, "strength", tbl.max_abs_z.map(lambda v: "" if pd.isna(v) else f"{v:.1f}"))
sel = st.dataframe(
    view, hide_index=True, width="stretch", height=300, on_select="rerun", selection_mode="single-row",
    column_config={"start_local": st.column_config.DatetimeColumn("Start (local)", format="YYYY-MM-DD HH:mm"),
                   "direction": "Type", "n_hours": st.column_config.NumberColumn("Hours"),
                   "vs_expected": "vs expected", "strength": "Strength (z)",
                   "detail": "Detail", "known_context": "Known context"})
rows = sel.selection.rows if sel and sel.selection else []
if rows:
    r = tbl.iloc[rows[0]]
elif len(tbl):  # default: strongest hourly demand event in the current filter, else the first event
    dem_ev = tbl[tbl.method == "demand_residual"]
    r = dem_ev.loc[dem_ev.max_abs_z.idxmax()] if len(dem_ev) else tbl.iloc[0]
else:
    r = None

if r is not None:
    st.subheader(f"Event detail: {r.start_local:%a %d %b %Y %H:%M}")
    w = sc[(sc.timestamp_local >= r.start_local - pd.Timedelta(days=2)) & (sc.timestamp_local <= r.end_local + pd.Timedelta(days=2))]
    long = w.melt(id_vars="timestamp_local", value_vars=["load_mw", "expected_load_mw"], var_name="s", value_name="mw")
    long["s"] = long.s.map({"load_mw": "Actual", "expected_load_mw": "Expected (model)"})
    long["gw"] = long.mw / 1000
    band = alt.Chart(pd.DataFrame({"a": [r.start_local], "b": [r.end_local]})).mark_rect(color="#f0efec").encode(x="a:T", x2="b:T")
    lines = alt.Chart(long).mark_line().encode(
        x=alt.X("timestamp_local:T", title=None), y=alt.Y("gw:Q", title="Load (GW)", scale=alt.Scale(zero=False)),
        color=alt.Color("s:N", scale=color_scale(["Actual", "Expected (model)"], [INK, BLUE])))
    pts = alt.Chart(w[w.is_anomaly].assign(gw=lambda x: x.load_mw / 1000)).mark_point(
        filled=True, size=70, color=ORANGE, stroke="white", strokeWidth=1.5).encode(
        x="timestamp_local:T", y="gw:Q",
        tooltip=[alt.Tooltip("timestamp_local:T", format="%a %d %b %H:00", title="Time"),
                 alt.Tooltip("gw:Q", format=".1f", title="Actual (GW)"), alt.Tooltip("robust_z:Q", format=".1f", title="z")])
    show(band + lines + pts, height=300)
    st.markdown(f"**{METHODS[r.method]}** - {r.detail}.  \n**Known context:** {r.known_context or 'none found'}")
    st.caption("Shaded: event period. Orange points: hours flagged by the hourly method. "
               "The first 4 weeks of 2015 have no expected value (model warm-up).")

with st.expander("How sensitive is the detector?"):
    t = inj.pivot_table(index="size_pct", columns="threshold_z", values="recall").mul(100).round(0)
    t.index = [f"{i}% change" for i in t.index]
    t.columns = [f"z >= {c:g}" + (" (used)" if c == 4 else "") for c in t.columns]
    st.dataframe(t, width="stretch")
    st.caption("Share (%) of synthetic spikes/dips caught when added to normal hours. With the threshold used, changes of "
               "about 12% or more are usually caught; changes below about 5% cannot be told apart from normal model error "
               "(no weather data). Method: docs/anomaly_methodology.md.")
