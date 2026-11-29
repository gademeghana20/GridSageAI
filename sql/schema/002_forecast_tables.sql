-- Forecast back-test results (Phase 5). Idempotent.
-- One row per UTC hour x model x evaluation fold. Actual load stays in fact_energy_hourly (join on timestamp_utc).
IF OBJECT_ID('dbo.forecast_backtest_hourly') IS NULL
CREATE TABLE dbo.forecast_backtest_hourly (
    timestamp_utc   DATETIME2(0)  NOT NULL REFERENCES dbo.fact_energy_hourly (timestamp_utc),
    fold            VARCHAR(20)   NOT NULL,   -- validation | test_2019 | test_2020
    model           VARCHAR(40)   NOT NULL,   -- e.g. gradient_boosting, entsoe_day_ahead
    predicted_mw    DECIMAL(12,2) NULL,
    CONSTRAINT PK_forecast_backtest PRIMARY KEY (timestamp_utc, fold, model)
);
GO

-- Monthly error per model and fold, local calendar month, hours where actual and prediction both exist
CREATE OR ALTER VIEW dbo.vw_forecast_accuracy_monthly AS
SELECT p.fold, p.model, YEAR(f.timestamp_local) AS [year], MONTH(f.timestamp_local) AS [month],
       COUNT(*)                                                        AS n_hours,
       AVG(ABS(f.load_mw - p.predicted_mw))                            AS mae_mw,
       100.0 * AVG(ABS(f.load_mw - p.predicted_mw) / NULLIF(f.load_mw, 0)) AS mape_pct,
       AVG(p.predicted_mw - f.load_mw)                                 AS bias_mw
FROM dbo.forecast_backtest_hourly p
JOIN dbo.fact_energy_hourly f ON f.timestamp_utc = p.timestamp_utc
WHERE f.load_mw IS NOT NULL AND p.predicted_mw IS NOT NULL
GROUP BY p.fold, p.model, YEAR(f.timestamp_local), MONTH(f.timestamp_local);
GO
