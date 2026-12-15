-- =============================================================================
-- 03_load_data.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Reproducible data loading documentation & post-load staging/merge
--          pattern into Oracle Star Schema tables.
--
-- Primary Reproducible Loader (Recommended for 7.08M-row Parquet + CSVs):
--   python src/database_loader.py
--
-- The Python loader (`src/database_loader.py`) connects via `python-oracledb`
-- (thin mode, no Oracle Client install needed), reads credentials from
-- environment variables (ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN), loads
-- `dim_date.csv`, `dim_airline.csv`, `dim_airport.csv`, and `dim_route.csv`
-- idempotently via MERGE/executemany, and streams `fact_flights.parquet` in
-- 50,000-row batches inside explicit transactions with duplicate protection.
--
-- Alternative: Oracle External Tables / SQL*Loader Direct Path
--   If loading CSVs directly on the Oracle database server host via SQL*Loader:
--     1. Export `fact_flights.parquet` to CSV if needed (`python -c ...`)
--     2. Run:
--        sqlldr userid=USER/PASS@DSN control=sql/loader/fact_flights.ctl direct=true
-- =============================================================================

-- Example Idempotent Oracle MERGE Template for Dimension Verification:
-- (Used when refreshing DIM_AIRLINE without duplicating AIRLINE_CODE)
/*
MERGE INTO DIM_AIRLINE tgt
USING (
    SELECT :1 AS AIRLINE_KEY,
           :2 AS AIRLINE_CODE,
           :3 AS DOT_AIRLINE_ID,
           :4 AS IATA_CODE,
           :5 AS AIRLINE_NAME,
           :6 AS CARRIER_GROUP
    FROM DUAL
) src
ON (tgt.AIRLINE_KEY = src.AIRLINE_KEY)
WHEN MATCHED THEN
    UPDATE SET
        tgt.AIRLINE_NAME  = src.AIRLINE_NAME,
        tgt.CARRIER_GROUP = src.CARRIER_GROUP
WHEN NOT MATCHED THEN
    INSERT (AIRLINE_KEY, AIRLINE_CODE, DOT_AIRLINE_ID, IATA_CODE, AIRLINE_NAME, CARRIER_GROUP)
    VALUES (src.AIRLINE_KEY, src.AIRLINE_CODE, src.DOT_AIRLINE_ID, src.IATA_CODE, src.AIRLINE_NAME, src.CARRIER_GROUP);
*/

-- Post-Load Optimizer Statistics Refresh (run as schema owner after initial load):
BEGIN
    DBMS_STATS.GATHER_TABLE_STATS(OWNNAME => USER, TABNAME => 'DIM_DATE',    CASCADE => TRUE);
    DBMS_STATS.GATHER_TABLE_STATS(OWNNAME => USER, TABNAME => 'DIM_AIRLINE', CASCADE => TRUE);
    DBMS_STATS.GATHER_TABLE_STATS(OWNNAME => USER, TABNAME => 'DIM_AIRPORT', CASCADE => TRUE);
    DBMS_STATS.GATHER_TABLE_STATS(OWNNAME => USER, TABNAME => 'DIM_ROUTE',   CASCADE => TRUE);
    DBMS_STATS.GATHER_TABLE_STATS(OWNNAME => USER, TABNAME => 'FACT_FLIGHTS', CASCADE => TRUE, ESTIMATE_PERCENT => 10);
END;
/
