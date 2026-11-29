"""Feature building for day-ahead load forecasting (Germany, hourly).

Information rule (deliberately strict): to forecast any hour of local day D we only use actual load
observed up to the end of local day D-2. All load lags are therefore >= 48 hours. ENTSO-E publishes its
day-ahead forecast on D-1 and can use more recent data and weather forecasts, so our task is harder.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd
from dateutil.easter import easter

LOAD_LAGS_H = [48, 72, 96, 120, 144, 168, 336]


def german_national_holidays(years) -> set:
    """Public holidays valid in ALL German states (regional holidays are not included)."""
    out = set()
    for y in years:
        e = easter(y)
        out |= {date(y, 1, 1), e - timedelta(days=2), e + timedelta(days=1), date(y, 5, 1),
                e + timedelta(days=39), e + timedelta(days=50), date(y, 10, 3), date(y, 12, 25), date(y, 12, 26)}
        if y == 2017:  # one-off national holiday: 500th anniversary of the Reformation
            out.add(date(2017, 10, 31))
    return out


def build_features(h: pd.DataFrame) -> pd.DataFrame:
    """h: cleaned hourly frame indexed by UTC timestamp (continuous hourly index)."""
    assert (h.index.to_series().diff().dropna() == pd.Timedelta(hours=1)).all(), "index must be continuous hourly"
    local = pd.DatetimeIndex(h.timestamp_local)
    day = local.tz_localize(None).normalize()
    hol = german_national_holidays(range(local.year.min() - 1, local.year.max() + 2))
    is_hol = pd.Series([d.date() in hol for d in day], index=h.index)
    doy = local.dayofyear.values

    f = pd.DataFrame(index=h.index)
    f["hour"] = local.hour
    f["dow"] = local.day_of_week
    f["month"] = local.month
    f["doy_sin"], f["doy_cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    f["is_holiday"] = is_hol.astype(int).values
    # days next to a holiday (bridge days) and the Christmas-New Year period behave differently
    f["near_holiday"] = pd.Series([((d - pd.Timedelta(days=1)).date() in hol) or ((d + pd.Timedelta(days=1)).date() in hol)
                                   for d in day], index=h.index).astype(int).values
    f["xmas_period"] = (((local.month == 12) & (local.day >= 24)) | ((local.month == 1) & (local.day <= 1))).astype(int)
    f["hour_dow"] = f.hour + 24 * f.dow  # combined category for the linear model

    load = h.load_mw
    for lag in LOAD_LAGS_H:
        f[f"load_lag_{lag}"] = load.shift(lag)
    f["load_lag168_was_holiday"] = is_hol.shift(168).fillna(False).astype(int)
    f["load_mean_24h_to_lag48"] = load.shift(48).rolling(24).mean()          # mean of the last fully known day
    # On the 25-hour autumn DST day the last local hour's 48 h lag lands in D-1 (not yet known):
    # use one hour earlier there so the information rule holds for every hour.
    day_s = pd.Series(day, index=h.index)
    too_recent = (day_s.shift(48) > day_s - pd.Timedelta(days=2)).values
    f.loc[too_recent, "load_lag_48"] = load.shift(49)[too_recent]
    f.loc[too_recent, "load_mean_24h_to_lag48"] = load.shift(49).rolling(24).mean()[too_recent]
    f["load_mean_same_hour_4w"] = sum(load.shift(168 * k) for k in range(1, 5)) / 4
    f["date_local"] = day
    return f
