-- GridSage schema (SQL Server / LocalDB). Idempotent: safe to re-run.
IF OBJECT_ID('dbo.fact_energy_hourly') IS NULL
BEGIN
    CREATE TABLE dbo.dataset_metadata (
        dataset_id          INT IDENTITY(1,1) CONSTRAINT PK_dataset_metadata PRIMARY KEY,
        dataset_name        NVARCHAR(200)  NOT NULL,
        source_org          NVARCHAR(200)  NOT NULL,
        source_url          NVARCHAR(500)  NOT NULL,
        version_label       NVARCHAR(50)   NOT NULL,
        file_sha256         CHAR(64)       NOT NULL,
        geographic_scope    NVARCHAR(200)  NOT NULL,
        measurement_freq    NVARCHAR(50)   NOT NULL,
        license_status      NVARCHAR(300)  NOT NULL,
        data_start_utc      DATETIME2(0)   NOT NULL,
        data_end_utc        DATETIME2(0)   NOT NULL,
        loaded_at_utc       DATETIME2(0)   NOT NULL CONSTRAINT DF_meta_loaded DEFAULT SYSUTCDATETIME()
    );

    CREATE TABLE dbo.dim_date (
        date_key        INT          NOT NULL CONSTRAINT PK_dim_date PRIMARY KEY,   -- yyyymmdd (Europe/Berlin local date)
        date_local      DATE         NOT NULL CONSTRAINT UQ_dim_date_date UNIQUE,
        [year]          SMALLINT     NOT NULL,
        [quarter]       TINYINT      NOT NULL,
        [month]         TINYINT      NOT NULL,
        month_name      NVARCHAR(12) NOT NULL,
        [day]           TINYINT      NOT NULL,
        day_of_week     TINYINT      NOT NULL,   -- 0 = Monday ... 6 = Sunday (fixed here; independent of DATEFIRST)
        day_name        NVARCHAR(12) NOT NULL,
        is_weekend      BIT          NOT NULL
    );

    CREATE TABLE dbo.fact_energy_hourly (
        timestamp_utc             DATETIME2(0)  NOT NULL CONSTRAINT PK_fact_energy_hourly PRIMARY KEY,
        dataset_id                INT           NOT NULL CONSTRAINT FK_fact_dataset REFERENCES dbo.dataset_metadata(dataset_id),
        date_key                  INT           NOT NULL CONSTRAINT FK_fact_date REFERENCES dbo.dim_date(date_key),
        timestamp_local           DATETIME2(0)  NOT NULL,   -- Europe/Berlin wall-clock time
        utc_offset_min            SMALLINT      NOT NULL,   -- 60 (CET) or 120 (CEST)
        hour_local                TINYINT       NOT NULL,
        load_mw                   DECIMAL(12,2) NULL,
        load_forecast_mw          DECIMAL(12,2) NULL,       -- ENTSO-E day-ahead forecast
        solar_mw                  DECIMAL(12,2) NULL,
        wind_mw                   DECIMAL(12,2) NULL,
        wind_onshore_mw           DECIMAL(12,2) NULL,
        wind_offshore_mw          DECIMAL(12,2) NULL,
        price_eur_mwh             DECIMAL(10,2) NULL,       -- DE-LU day-ahead; only from 2018-09-30 23:00 UTC
        solar_wind_mw             DECIMAL(12,2) NULL,
        solar_wind_pct_of_load    DECIMAL(8,3)  NULL,       -- wind+solar generation relative to load (not total renewables)
        flag_solar_masked         BIT           NOT NULL,
        flag_filled_solar         BIT           NOT NULL,
        flag_filled_wind          BIT           NOT NULL,
        flag_filled_wind_onshore  BIT           NOT NULL,
        flag_filled_wind_offshore BIT           NOT NULL
    );

    CREATE INDEX IX_fact_date ON dbo.fact_energy_hourly(date_key) INCLUDE (load_mw, solar_mw, wind_mw, price_eur_mwh);
END
