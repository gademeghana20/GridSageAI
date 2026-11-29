-- Core analytical queries for GridSage. Each is read-only and uses the views in sql/views.
-- Scope: Germany national, hourly, 2015-01-01 .. 2020-09-30 (UTC). Complete days only unless noted.

-- Q1. Top 10 highest-demand days (peak hourly load) with ranking
SELECT TOP 10 RANK() OVER (ORDER BY peak_load_mw DESC) AS rnk, date_local, day_name, peak_load_mw, avg_load_mw
FROM dbo.vw_daily_energy
WHERE is_complete_day = 1
ORDER BY peak_load_mw DESC;

-- Q2. Weekday vs weekend demand per year (complete days)
SELECT [year],
       AVG(CASE WHEN is_weekend = 0 THEN avg_load_mw END) AS weekday_avg_load_mw,
       AVG(CASE WHEN is_weekend = 1 THEN avg_load_mw END) AS weekend_avg_load_mw,
       100.0 * (AVG(CASE WHEN is_weekend = 1 THEN avg_load_mw END) /
                AVG(CASE WHEN is_weekend = 0 THEN avg_load_mw END) - 1) AS weekend_vs_weekday_pct
FROM dbo.vw_daily_energy
WHERE is_complete_day = 1
GROUP BY [year]
ORDER BY [year];

-- Q3. 7-day rolling average of daily mean load (window function, complete days)
SELECT date_local, avg_load_mw,
       AVG(avg_load_mw) OVER (ORDER BY date_local ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS load_7d_avg_mw
FROM dbo.vw_daily_energy
WHERE is_complete_day = 1
ORDER BY date_local;

-- Q4. Month-over-month and year-over-year change in average load (LAG)
-- LAG(,1) assumes consecutive months are present; the only months missing are Oct-Dec 2020 (end of data).
SELECT [year], [month], avg_load_mw,
       100.0 * (avg_load_mw / LAG(avg_load_mw, 1)  OVER (ORDER BY [year], [month]) - 1) AS mom_pct,
       100.0 * (avg_load_mw / LAG(avg_load_mw, 12) OVER (ORDER BY [year], [month]) - 1) AS yoy_pct
FROM dbo.vw_monthly_energy
ORDER BY [year], [month];

-- Q5. Typical daily shape: average load by local hour, weekday vs weekend
SELECT hour_local,
       MAX(CASE WHEN is_weekend = 0 THEN avg_load_mw END) AS weekday_avg_load_mw,
       MAX(CASE WHEN is_weekend = 1 THEN avg_load_mw END) AS weekend_avg_load_mw
FROM dbo.vw_hourly_profile
GROUP BY hour_local
ORDER BY hour_local;

-- Q6. Wind + solar generation as % of load by year (only hours where all three values exist)
SELECT YEAR(timestamp_local) AS [year],
       100.0 * SUM(solar_wind_mw) / SUM(load_mw) AS solar_wind_pct_of_load,
       COUNT(*) AS n_hours
FROM dbo.fact_energy_hourly
WHERE solar_wind_mw IS NOT NULL AND load_mw IS NOT NULL
GROUP BY YEAR(timestamp_local)
ORDER BY [year];

-- Q7. ENTSO-E day-ahead forecast accuracy by year (benchmark)
SELECT * FROM dbo.vw_entsoe_forecast_error ORDER BY [year];

-- Q8. Negative-price hours by year (price exists from 2018-09-30 23:00 UTC only; partial 2018 and 2020)
SELECT YEAR(timestamp_local) AS [year], COUNT(*) AS priced_hours,
       SUM(CASE WHEN price_eur_mwh < 0 THEN 1 ELSE 0 END) AS negative_price_hours,
       AVG(price_eur_mwh) AS avg_price_eur_mwh
FROM dbo.fact_energy_hourly
WHERE price_eur_mwh IS NOT NULL
GROUP BY YEAR(timestamp_local)
ORDER BY [year];

-- Q9. Data-quality audit: how many hours were altered by cleaning, by flag
SELECT SUM(CAST(flag_solar_masked AS INT)) AS solar_masked, SUM(CAST(flag_filled_solar AS INT)) AS solar_filled,
       SUM(CAST(flag_filled_wind AS INT)) AS wind_filled, SUM(CAST(flag_filled_wind_offshore AS INT)) AS wind_offshore_filled
FROM dbo.fact_energy_hourly;
