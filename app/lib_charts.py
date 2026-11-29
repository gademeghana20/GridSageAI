"""Shared chart theme and helpers (Altair). Palette: validated default categorical order, light mode."""
import altair as alt
import streamlit as st

BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#b5b4ae", "#e4e3df"
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


@alt.theme.register("gridsage", enable=True)
def _theme():
    return alt.theme.ThemeConfig({
        "config": {
            "background": "transparent",
            "view": {"stroke": None},
            "font": "sans-serif",
            "axis": {"labelColor": INK2, "titleColor": INK2, "gridColor": GRID, "domainColor": GRID,
                     "tickColor": GRID, "labelFontSize": 11, "titleFontSize": 11, "titleFontWeight": "normal"},
            "legend": {"labelColor": INK2, "titleColor": INK2, "orient": "top", "labelFontSize": 11, "title": None},
            "title": {"color": INK, "fontSize": 13, "fontWeight": "normal", "anchor": "start"},
            "line": {"strokeWidth": 2},
            "point": {"size": 64, "filled": True},
            "bar": {"cornerRadiusEnd": 4},
            "range": {"category": [BLUE, ORANGE, AQUA, YELLOW]},
        }
    })


def show(chart, height=None):
    if height:
        chart = chart.properties(height=height)
    st.altair_chart(chart, width="stretch", theme=None)


def color_scale(domain, colors):
    return alt.Scale(domain=list(domain), range=list(colors))
