-- Reusable analytical views. Re-runnable (CREATE OR ALTER).
-- Units: hourly MW values are treated as MWh per hour, so SUM(mw) = MWh.
-- load_gwh etc. are only meaningful for COMPLETE days/months (see is_complete_day).

CREATE OR ALTER VIEW dbo.vw_daily_energy AS
WITH d AS (
    SELECT f.date_key,
           COUNT(*)                           AS hours_in_data,
           MIN(f.utc_offset_min)              AS min_offset,
           MAX(f.utc_offset_min)              AS max_offset,
           AVG(f.load_mw)                     AS avg_load_mw,
           MAX(f.load_mw)                     AS peak_load_mw,
           MIN(f.load_mw)                     AS min_load_mw,
           SUM(f.load_mw) / 1000.0            AS load_gwh,
           SUM(f.solar_mw) / 1000.0           AS solar_gwh,
           SUM(f.wind_mw) / 1000.0            AS wind_gwh,
           COUNT(f.load_mw)                   AS load_hours_present,
           COUNT(f.solar_mw)                  AS solar_hours_present,
           COUNT(f.wind_mw)                   AS wind_hours_present,
           AVG(f.price_eur_mwh)               AS avg_price_eur_mwh
    FROM dbo.fact_energy_hourly f
    GROUP BY f.date_key
)
SELECT dd.date_local, dd.[year], dd.[month], dd.day_of_week, dd.day_name, dd.is_weekend,
       d.hours_in_data,
       -- complete = 24 hours, or a DST-change day (both offsets present) with 23/25 hours
       CAST(CASE WHEN d.hours_in_data = 24 AND d.min_offset = d.max_offset THEN 1
                 WHEN d.hours_in_data IN (23, 25) AND d.min_offset <> d.max_offset THEN 1
                 ELSE 0 END AS BIT) AS is_complete_day,
       d.avg_load_mw, d.peak_load_mw, d.min_load_mw, d.load_gwh, d.solar_gwh, d.wind_gwh,
       d.load_hours_present, d.solar_hours_present, d.wind_hours_present, d.avg_price_eur_mwh
FROM d JOIN dbo.dim_date dd ON dd.date_key = d.date_key;
GO

CREATE OR ALTER VIEW dbo.vw_monthly_energy AS
SELECT [year], [month],
       COUNT(*)                         AS days_in_month_data,
       SUM(CAST(is_complete_day AS INT)) AS complete_days,
       AVG(avg_load_mw)                 AS avg_load_mw,   -- mean of daily means (complete days only)
       MAX(peak_load_mw)                AS peak_load_mw,
       SUM(load_gwh)                    AS load_gwh,
       SUM(solar_gwh)                   AS solar_gwh,
       SUM(wind_gwh)                    AS wind_gwh
FROM dbo.vw_daily_energy
WHERE is_complete_day = 1
GROUP BY [year], [month];
GO

CREATE OR ALTER VIEW dbo.vw_hourly_profile AS
SELECT is_weekend = dd.is_weekend, f.hour_local,
       AVG(f.load_mw) AS avg_load_mw, AVG(f.solar_mw) AS avg_solar_mw, AVG(f.wind_mw) AS avg_wind_mw,
       COUNT(f.load_mw) AS n_obs
FROM dbo.fact_energy_hourly f JOIN dbo.dim_date dd ON dd.date_key = f.date_key
GROUP BY dd.is_weekend, f.hour_local;
GO

-- ENTSO-E day-ahead forecast error (rows where both values exist). Benchmark for our own models.
CREATE OR ALTER VIEW dbo.vw_entsoe_forecast_error AS
SELECT [year] = YEAR(f.timestamp_local),
       COUNT(*)                                              AS n_hours,
       AVG(ABS(f.load_mw - f.load_forecast_mw))              AS mae_mw,
       SQRT(AVG(POWER(CAST(f.load_mw - f.load_forecast_mw AS FLOAT), 2))) AS rmse_mw,
       100.0 * AVG(ABS(f.load_mw - f.load_forecast_mw) / NULLIF(f.load_mw, 0)) AS mape_pct
FROM dbo.fact_energy_hourly f
WHERE f.load_mw IS NOT NULL AND f.load_forecast_mw IS NOT NULL
GROUP BY YEAR(f.timestamp_local);
GO
