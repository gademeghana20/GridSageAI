-- Anomaly detection results (Phase 6). Idempotent.
IF OBJECT_ID('dbo.anomaly_hourly_score') IS NULL
CREATE TABLE dbo.anomaly_hourly_score (
    timestamp_utc     DATETIME2(0)  NOT NULL PRIMARY KEY REFERENCES dbo.fact_energy_hourly (timestamp_utc),
    expected_load_mw  DECIMAL(12,2) NULL,   -- leave-one-year-out model; NULL in the 4-week warm-up
    residual_mw       DECIMAL(12,2) NULL,   -- actual - expected
    robust_z          DECIMAL(9,3)  NULL,   -- residual / (1.4826 * MAD of that year's residuals)
    is_anomaly        BIT           NOT NULL
);
GO

IF OBJECT_ID('dbo.anomaly_event') IS NULL
CREATE TABLE dbo.anomaly_event (
    event_id           INT           NOT NULL PRIMARY KEY,
    method             VARCHAR(30)   NOT NULL,   -- demand_residual | daily_residual | daily_shape | data_quality
    series             VARCHAR(30)   NOT NULL,
    direction          VARCHAR(30)   NOT NULL,   -- above_expected | below_expected | unusual_shape | stuck_value | unusual_ramp
    start_utc          DATETIME2(0)  NOT NULL,
    end_utc            DATETIME2(0)  NOT NULL,
    start_local        DATETIME2(0)  NOT NULL,
    end_local          DATETIME2(0)  NOT NULL,
    n_hours            INT           NOT NULL,
    max_abs_z          DECIMAL(9,3)  NULL,
    mean_residual_mw   DECIMAL(12,2) NULL,
    mean_residual_pct  DECIMAL(9,3)  NULL,
    detail             NVARCHAR(200) NOT NULL,
    known_context      NVARCHAR(400) NOT NULL    -- calendar context only; context is not proof of cause
);
GO

-- One row per local day with anomaly counts by method (for dashboards and the AI analyst)
CREATE OR ALTER VIEW dbo.vw_anomaly_daily AS
SELECT CAST(start_local AS DATE) AS date_local, method,
       COUNT(*) AS n_events, SUM(n_hours) AS n_hours, MAX(max_abs_z) AS max_abs_z,
       MAX(known_context) AS known_context
FROM dbo.anomaly_event
GROUP BY CAST(start_local AS DATE), method;
GO
