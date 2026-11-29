import altair as alt
import pandas as pd
import streamlit as st

from lib_charts import BLUE, INK2, ORANGE, SEQ_BLUE, color_scale, show
from lib_data import load, require_snapshot

require_snapshot()
h = load("hourly")

st.title("Demand patterns")
st.caption("How demand changes by hour, weekday and season, and how prices relate to wind and solar.")

years = sorted(h.year.unique())
y0, y1 = st.select_slider("Years (local calendar)", options=years, value=(years[0], years[-1]))
f = h[(h.year >= y0) & (h.year <= y1)]
st.caption(f"{len(f):,} hours selected. 2020 covers January-September only.")

DAYTYPE = color_scale(["Weekday", "Weekend"], [BLUE, ORANGE])

c1, c2 = st.columns(2)
with c1:
    st.subheader("Typical day")
    p = (f.assign(day_type=f.is_weekend.map({False: "Weekday", True: "Weekend"}))
         .groupby(["day_type", "hour_local"]).load_mw.mean().div(1000).rename("gw").reset_index())
    hover = alt.selection_point(fields=["hour_local"], nearest=True, on="pointerover", empty=False, clear="pointerout")
    base = alt.Chart(p).encode(x=alt.X("hour_local:Q", title="Local hour", scale=alt.Scale(domain=[0, 23]),
                                       axis=alt.Axis(values=list(range(0, 24, 3)))),
                               y=alt.Y("gw:Q", title="Average load (GW)", scale=alt.Scale(zero=False)),
                               color=alt.Color("day_type:N", scale=DAYTYPE))
    wide = p.pivot(index="hour_local", columns="day_type", values="gw").reset_index()
    rule = alt.Chart(wide).mark_rule(color=INK2).encode(
        x="hour_local:Q", opacity=alt.condition(hover, alt.value(0.5), alt.value(0)),
        tooltip=[alt.Tooltip("hour_local:Q", title="Hour"), alt.Tooltip("Weekday:Q", format=".1f", title="Weekday (GW)"),
                 alt.Tooltip("Weekend:Q", format=".1f", title="Weekend (GW)")]).add_params(hover)
    show(base.mark_line() + rule, height=280)
with c2:
    st.subheader("Average load by weekday")
    w = f.groupby("day_of_week").load_mw.mean().div(1000).rename("gw").reset_index()
    w["day"] = w.day_of_week.map(dict(enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])))
    w["day_type"] = w.day_of_week.map(lambda d: "Weekend" if d >= 5 else "Weekday")
    show(alt.Chart(w).mark_bar(size=30).encode(
        x=alt.X("day:N", sort=list(w.day), title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("gw:Q", title="Average load (GW)"), color=alt.Color("day_type:N", scale=DAYTYPE),
        tooltip=[alt.Tooltip("day:N", title="Day"), alt.Tooltip("gw:Q", title="Avg load (GW)", format=".1f")]), height=280)

st.subheader("Load by hour and month")
hm = f.groupby(["month", "hour_local"]).load_mw.mean().div(1000).rename("gw").reset_index()
show(alt.Chart(hm).mark_rect(stroke="white", strokeWidth=1).encode(
    x=alt.X("hour_local:O", title="Local hour", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("month:O", title="Month"),
    color=alt.Color("gw:Q", title="Avg load (GW)", scale=alt.Scale(range=SEQ_BLUE), legend=alt.Legend(orient="right")),
    tooltip=[alt.Tooltip("month:O", title="Month"), alt.Tooltip("hour_local:O", title="Hour"),
             alt.Tooltip("gw:Q", title="Avg load (GW)", format=".1f")]), height=320)
st.caption("Darker = higher demand. Winter daytime hours are the highest-demand periods; summer nights the lowest.")

st.subheader("What moves the price?")
pr = f.dropna(subset=["price_eur_mwh", "residual_load_mw"])
if len(pr) < 100:
    st.info("Price data exists only from 30 Sep 2018. Include 2018-2020 in the year filter to see this chart.")
else:
    # Spearman rank correlation = Pearson correlation of ranks (avoids a SciPy dependency in the hosted app)
    rk = pr[["price_eur_mwh", "load_mw", "residual_load_mw"]].rank()
    rho_load = rk.price_eur_mwh.corr(rk.load_mw)
    rho_res = rk.price_eur_mwh.corr(rk.residual_load_mw)
    smp = pr.sample(min(3000, len(pr)), random_state=1).assign(res_gw=lambda x: x.residual_load_mw / 1000,
                                                               load_gw=lambda x: x.load_mw / 1000)
    a, b = st.columns(2)
    tip = [alt.Tooltip("timestamp_local:T", title="Time", format="%Y-%m-%d %H:00"),
           alt.Tooltip("price_eur_mwh:Q", title="Price (EUR/MWh)", format=".1f"),
           alt.Tooltip("load_gw:Q", title="Load (GW)", format=".1f"), alt.Tooltip("res_gw:Q", title="Residual load (GW)", format=".1f")]
    with a:
        show(alt.Chart(smp, title=f"Price vs total load (rank correlation {rho_load:.2f})").mark_circle(size=14, opacity=0.35, color=BLUE)
             .encode(x=alt.X("load_gw:Q", title="Load (GW)", scale=alt.Scale(zero=False)),
                     y=alt.Y("price_eur_mwh:Q", title="Price (EUR/MWh)"), tooltip=tip), height=300)
    with b:
        show(alt.Chart(smp, title=f"Price vs residual load (rank correlation {rho_res:.2f})").mark_circle(size=14, opacity=0.35, color=ORANGE)
             .encode(x=alt.X("res_gw:Q", title="Residual load = load - wind - solar (GW)"),
                     y=alt.Y("price_eur_mwh:Q", title="Price (EUR/MWh)"), tooltip=tip), height=300)
    st.caption(f"{len(pr):,} priced hours in the selection (3,000-point sample shown). When wind and solar cover more of demand, "
               "prices tend to be lower and sometimes negative. This is an association, consistent with merit-order pricing, "
               "not proof from this data alone.")
