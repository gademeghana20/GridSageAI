import datetime as dt

import altair as alt
import pandas as pd
import streamlit as st

from lib_charts import AQUA, BLUE, INK, INK2, MUTED, ORANGE, YELLOW, color_scale, show
from lib_data import FOLD_NAMES, MODEL_NAMES, load, require_snapshot

require_snapshot()
fc = load("forecasts")
fm = load("forecast_metrics")

st.title("Day-ahead demand forecasting")
st.caption("Back-test on historical data: each model forecasts all 24 hours of the next day using only actual demand "
           "known up to the end of the day before yesterday. Models never saw the test year during training.")

fold = st.radio("Test period", ["test_2019", "test_2020"], format_func=FOLD_NAMES.get, horizontal=True)
m = fm[fm.fold == fold].copy()
m["Model"] = m.model.map(MODEL_NAMES)

c1, c2, c3 = st.columns(3)
ours, off = m.set_index("model").loc["gradient_boosting"], m.set_index("model").loc["entsoe_day_ahead"]
c1.metric("Our model (gradient boosting)", f"{ours.mape_pct:.2f}% error", border=True,
          help="MAPE: mean absolute percentage error. Lower is better.")
c2.metric("ENTSO-E official forecast", f"{off.mape_pct:.2f}% error", border=True)
c3.metric("Hours compared", f"{int(ours.n_hours):,}", border=True, help="Identical hours for every model.")

st.subheader("Forecast error by model")
m = m.sort_values("mape_pct")
m["role"] = m.model.map(lambda x: "Ours" if x == "gradient_boosting" else "ENTSO-E" if x == "entsoe_day_ahead" else "Other")
m["label"] = m.mape_pct.map(lambda v: f"{v:.2f}%")
bars = alt.Chart(m).encode(y=alt.Y("Model:N", sort=list(m.Model), title=None),
                           x=alt.X("mape_pct:Q", title="MAPE % (lower is better)",
                                   scale=alt.Scale(domain=[0, float(m.mape_pct.max()) * 1.12])))
show(bars.mark_bar(size=18).encode(
         color=alt.Color("role:N", scale=color_scale(["Ours", "ENTSO-E", "Other"], [BLUE, ORANGE, MUTED]), legend=None),
         tooltip=[alt.Tooltip("Model:N"), alt.Tooltip("mape_pct:Q", title="MAPE %", format=".2f"),
                  alt.Tooltip("mae_mw:Q", title="MAE (MW)", format=",.0f"), alt.Tooltip("bias_mw:Q", title="Bias (MW)", format="+,.0f"),
                  alt.Tooltip("mape_holidays_pct:Q", title="MAPE on holidays %", format=".2f")])
     + bars.mark_text(align="left", dx=4, color=INK2, fontSize=11).encode(text="label"), height=260)

st.subheader("Actual vs forecast for one week")
f = fc[fc.fold == fold]
dmin, dmax = f.timestamp_local.min().date(), (f.timestamp_local.max() - pd.Timedelta(days=6)).date()
default = dt.date(2019, 2, 4) if fold == "test_2019" else dt.date(2020, 3, 16)
c1, c2 = st.columns([1, 2])
start = c1.date_input("Week starting", value=default, min_value=dmin, max_value=dmax)
choices = ["gradient_boosting", "entsoe_day_ahead", "hybrid_entsoe_plus_gb", "seasonal_naive_168h", "ridge"]
sel = c2.multiselect("Forecasts to show", choices, default=["gradient_boosting", "entsoe_day_ahead"],
                     format_func=MODEL_NAMES.get, max_selections=3)
wk = f[(f.timestamp_local >= pd.Timestamp(start)) & (f.timestamp_local < pd.Timestamp(start) + pd.Timedelta(days=7))]
long = wk.melt(id_vars="timestamp_local", value_vars=["load_mw"] + sel, var_name="series", value_name="mw")
long["series"] = long.series.map({"load_mw": "Actual", **MODEL_NAMES})
long["gw"] = long.mw / 1000
names = ["Actual"] + [MODEL_NAMES[s] for s in sel]
palette = {"Actual": INK, MODEL_NAMES["gradient_boosting"]: BLUE, MODEL_NAMES["entsoe_day_ahead"]: ORANGE,
           MODEL_NAMES["hybrid_entsoe_plus_gb"]: AQUA, MODEL_NAMES["seasonal_naive_168h"]: YELLOW, MODEL_NAMES["ridge"]: MUTED}
hover = alt.selection_point(fields=["timestamp_local"], nearest=True, on="pointerover", empty=False, clear="pointerout")
lines = alt.Chart(long).mark_line().encode(
    x=alt.X("timestamp_local:T", title=None), y=alt.Y("gw:Q", title="Load (GW)", scale=alt.Scale(zero=False)),
    color=alt.Color("series:N", scale=color_scale(names, [palette[n] for n in names]), sort=names))
wide = wk.assign(**{c: wk[c] / 1000 for c in ["load_mw"] + sel})
rule = alt.Chart(wide).mark_rule(color=INK2).encode(
    x="timestamp_local:T", opacity=alt.condition(hover, alt.value(0.5), alt.value(0)),
    tooltip=[alt.Tooltip("timestamp_local:T", title="Time", format="%a %d %b %H:00"),
             alt.Tooltip("load_mw:Q", title="Actual (GW)", format=".1f")]
            + [alt.Tooltip(f"{s}:Q", title=f"{MODEL_NAMES[s]} (GW)", format=".1f") for s in sel]).add_params(hover)
show(lines + rule, height=320)

st.subheader("Error by month")
ff = fc[fc.fold == fold].dropna(subset=["gradient_boosting", "entsoe_day_ahead", "load_mw"])
mon = pd.DataFrame({"month": ff.timestamp_local.dt.to_period("M").dt.to_timestamp(),
                    MODEL_NAMES["gradient_boosting"]: (ff.gradient_boosting - ff.load_mw).abs() / ff.load_mw * 100,
                    MODEL_NAMES["entsoe_day_ahead"]: (ff.entsoe_day_ahead - ff.load_mw).abs() / ff.load_mw * 100})
mon = mon.groupby("month").mean().reset_index().melt("month", var_name="series", value_name="mape")
two = [MODEL_NAMES["gradient_boosting"], MODEL_NAMES["entsoe_day_ahead"]]
show(alt.Chart(mon).mark_line(point=True).encode(
    x=alt.X("month:T", title=None, axis=alt.Axis(format="%b %Y")), y=alt.Y("mape:Q", title="MAPE %"),
    color=alt.Color("series:N", scale=color_scale(two, [BLUE, ORANGE])),
    tooltip=[alt.Tooltip("month:T", format="%B %Y", title="Month"), alt.Tooltip("series:N", title="Forecast"),
             alt.Tooltip("mape:Q", title="MAPE %", format=".2f")]), height=260)

with st.expander("How to read these results (limitations)", expanded=True):
    st.markdown("""
- In 2019 the official ENTSO-E forecast was **systematically too low by about 1.3 GW** on average; much of our advantage that year comes from that. In 2018 (validation) the two were close (2.66% vs 2.78%).
- Our model uses **no weather data**. It is weaker on **public holidays** (about 4.2% error vs about 2.3% on normal days).
- In 2020 both forecasts struggled in March-April (COVID-19 measures); ENTSO-E was more accurate in June-August 2020.
- These are **back-tests on 2015-2020 history**, not live forecasts. Method: `docs/forecasting_methodology.md`.
""")
