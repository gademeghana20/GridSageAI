import altair as alt
import pandas as pd
import streamlit as st

from lib_charts import AQUA, BLUE, INK2, ORANGE, show
from lib_data import load, require_snapshot

require_snapshot()
k = load("kpis_by_year")
daily = load("daily")
fm = load("forecast_metrics")

st.title("Germany's electricity demand at a glance")
st.caption("National hourly data, 1 Jan 2015 - 30 Sep 2020. All figures are observed historical data; "
           "patterns shown here do not by themselves prove causes.")

# headline tiles: last full year (2019) with change vs 2018
y, p = k.set_index("year").loc[2019], k.set_index("year").loc[2018]
t = fm[fm.fold == "test_2019"].set_index("model").mape_pct
c1, c2, c3, c4 = st.columns(4)
c1.metric("Electricity used, 2019", f"{y.total_twh:,.0f} TWh", f"{(y.total_twh / p.total_twh - 1) * 100:+.1f}% vs 2018",
          delta_color="off", border=True)
c2.metric("Peak hourly demand, 2019", f"{y.peak_load_gw:.1f} GW", f"{y.peak_load_gw - p.peak_load_gw:+.1f} GW vs 2018",
          delta_color="off", border=True)
c3.metric("Wind + solar / load, 2019", f"{y.wind_solar_share_pct:.1f}%",
          f"{y.wind_solar_share_pct - p.wind_solar_share_pct:+.1f} pts vs 2018", delta_color="off", border=True,
          help="Wind + solar generation divided by load. Not the full renewable share (excludes hydro, biomass).")
c4.metric("Our forecast error, 2019", f"{t['gradient_boosting']:.2f}%",
          f"ENTSO-E official: {t['entsoe_day_ahead']:.2f}%", delta_color="off", delta_arrow="off", border=True,
          help="Mean absolute percentage error of day-ahead load forecasts on the unseen test year. See Forecasting.")

st.subheader("Daily demand over time")
d = daily[daily.is_complete_day].copy()
d["avg_gw"] = d.avg_load_mw / 1000
d["week_gw"] = d.avg_gw.rolling(7, center=True).mean()
d["trend_gw"] = d.avg_gw.rolling(28, center=True).mean()
base = alt.Chart(d).encode(x=alt.X("date_local:T", title=None))
hover = alt.selection_point(fields=["date_local"], nearest=True, on="pointerover", empty=False, clear="pointerout")
raw = base.mark_line(color=BLUE, strokeWidth=1, opacity=0.4).encode(y=alt.Y("week_gw:Q", title="Average load (GW)",
                                                                           scale=alt.Scale(zero=False)))
trend = base.mark_line(color=BLUE).encode(y="trend_gw:Q")
rule = base.mark_rule(color=INK2, strokeWidth=1).encode(
    opacity=alt.condition(hover, alt.value(0.6), alt.value(0)),
    tooltip=[alt.Tooltip("date_local:T", title="Date"), alt.Tooltip("avg_gw:Q", title="Daily avg (GW)", format=".1f"),
             alt.Tooltip("trend_gw:Q", title="28-day avg (GW)", format=".1f"),
             alt.Tooltip("peak_load_mw:Q", title="Peak (MW)", format=",.0f")]).add_params(hover)
show(raw + trend + rule, height=280)
st.caption("Thin line: 7-day rolling average. Thick line: 28-day rolling average. Hover for the exact daily value. Winters are high, summers low; "
           "spring 2020 is unusually low (coincides with COVID-19 restrictions).")

left, right = st.columns(2)
with left:
    st.subheader("Wind + solar relative to demand")
    kk = k.copy()
    kk["label"] = kk.wind_solar_share_pct.map(lambda v: f"{v:.0f}%")
    kk["year_s"] = kk.year.astype(str).where(kk.year < 2020, "2020*")
    ch = alt.Chart(kk).encode(x=alt.X("year_s:O", title=None, axis=alt.Axis(labelAngle=0)),
                              y=alt.Y("wind_solar_share_pct:Q", title="% of load", scale=alt.Scale(domain=[0, 50])))
    show(ch.mark_line(color=AQUA) + ch.mark_point(color=AQUA, size=80)
         + ch.mark_text(dy=-12, color=INK2, fontSize=11).encode(text="label")
         + ch.mark_point(opacity=0, size=400).encode(tooltip=[alt.Tooltip("year_s:O", title="Year"),
                                                               alt.Tooltip("wind_solar_share_pct:Q", title="% of load", format=".1f")]),
         height=260)
    st.caption("*2020 covers January-September only.")
with right:
    st.subheader("Weekday vs weekend demand")
    w = daily[daily.is_complete_day].assign(year=lambda x: x.date_local.dt.year)
    g = w.groupby(["year", "is_weekend"]).avg_load_mw.mean().unstack()
    g = ((g[True] / g[False] - 1) * 100).rename("pct").reset_index()
    g["label"] = g.pct.map(lambda v: f"{v:.1f}%")
    ch = alt.Chart(g).encode(x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
                             y=alt.Y("pct:Q", title="Weekend vs weekday (%)", scale=alt.Scale(domain=[-25, 0])))
    show(ch.mark_bar(color=ORANGE, size=28) + ch.mark_text(dy=12, color=INK2, fontSize=11).encode(text="label")
         + ch.mark_bar(opacity=0, size=28).encode(tooltip=[alt.Tooltip("year:O", title="Year"),
                                                            alt.Tooltip("pct:Q", title="Weekend vs weekday %", format=".1f")]),
         height=260)
    st.caption("Average daily load on weekends compared with weekdays, by year (complete days).")

st.subheader("Key findings")
st.markdown(f"""
- **Three demand cycles:** yearly (February highest, May lowest), weekly (Sunday lowest) and daily (lowest 02:00-05:00, peak about 11:00).
- **Weekends are about 18% lower** than weekdays of the same week, in 99% of weeks (paired test, 299 weeks).
- **Wind + solar** grew from {k.wind_solar_share_pct.iloc[0]:.0f}% of load (2015) to {k.wind_solar_share_pct.iloc[-1]:.0f}% (Jan-Sep 2020).
- **Prices follow residual load** (load minus wind and solar) much more closely than total load (rank correlation 0.82 vs 0.53, Sep 2018 - Sep 2020).
- **Day-ahead forecast:** our model's error was {t['gradient_boosting']:.2f}% in 2019 vs {t['entsoe_day_ahead']:.2f}% for the official forecast, largely because the official forecast ran systematically low that year (see Forecasting).
- **Anomalies:** about 0.7% of hours are unusual; the most common explanation is regional holidays such as Corpus Christi.
""")
