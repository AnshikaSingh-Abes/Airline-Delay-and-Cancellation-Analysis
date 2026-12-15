-- =============================================================================
-- 01_create_tables.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Create Star Schema dimension and fact tables for Airline Delay &
--          Cancellation Analysis (USDOT BTS 2024 dataset).
-- =============================================================================

-- Clean drop block (safe for idempotent re-execution in Oracle 12c+)
BEGIN
    FOR t IN (
        SELECT table_name
        FROM user_tables
        WHERE table_name IN ('FACT_FLIGHTS', 'DIM_ROUTE', 'DIM_AIRPORT', 'DIM_AIRLINE', 'DIM_DATE')
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- 1. DIM_DATE: Calendar dimension (366 days in 2024 leap year)
CREATE TABLE DIM_DATE (
    DATE_KEY        NUMBER(8)      NOT NULL,
    FLIGHT_DATE     DATE           NOT NULL,
    YEAR_NUM        NUMBER(4)      NOT NULL,
    QUARTER_NUM     NUMBER(1)      NOT NULL,
    MONTH_NUM       NUMBER(2)      NOT NULL,
    MONTH_NAME      VARCHAR2(15)   NOT NULL,
    MONTH_ABBR      VARCHAR2(3)    NOT NULL,
    DAY_OF_MONTH    NUMBER(2)      NOT NULL,
    DAY_OF_WEEK     NUMBER(1)      NOT NULL,
    DAY_NAME        VARCHAR2(10)   NOT NULL,
    IS_WEEKEND      NUMBER(1)      NOT NULL
);

-- 2. DIM_AIRLINE: Reporting carrier dimension (15 carriers in 2024)
CREATE TABLE DIM_AIRLINE (
    AIRLINE_KEY     NUMBER(5)      NOT NULL,
    AIRLINE_CODE    VARCHAR2(10)   NOT NULL,
    DOT_AIRLINE_ID  NUMBER(10)     NOT NULL,
    IATA_CODE       VARCHAR2(10)   NOT NULL,
    AIRLINE_NAME    VARCHAR2(100)  NOT NULL,
    CARRIER_GROUP   VARCHAR2(40)   NOT NULL
);

-- 3. DIM_AIRPORT: Role-playing airport dimension (348 airports in 2024)
CREATE TABLE DIM_AIRPORT (
    AIRPORT_KEY     NUMBER(6)      NOT NULL,
    AIRPORT_CODE    VARCHAR2(10)   NOT NULL,
    DOT_AIRPORT_ID  NUMBER(10)     NOT NULL,
    CITY_NAME       VARCHAR2(100)  NOT NULL,
    CITY_SHORT      VARCHAR2(60)   NOT NULL,
    STATE_CODE      VARCHAR2(5)    NOT NULL,
    STATE_NAME      VARCHAR2(60)   NOT NULL,
    WAC_CODE        NUMBER(5)      NOT NULL
);

-- 4. DIM_ROUTE: Directed airport-pair route dimension (6,805 routes in 2024)
CREATE TABLE DIM_ROUTE (
    ROUTE_KEY           NUMBER(8)     NOT NULL,
    ROUTE_CODE          VARCHAR2(25)  NOT NULL,
    ORIGIN_AIRPORT_KEY  NUMBER(6)     NOT NULL,
    DEST_AIRPORT_KEY    NUMBER(6)     NOT NULL,
    ORIGIN_CODE         VARCHAR2(10)  NOT NULL,
    DEST_CODE           VARCHAR2(10)  NOT NULL,
    DISTANCE_MILES      NUMBER(8,2)   NOT NULL,
    DISTANCE_GROUP      NUMBER(2)     NOT NULL
);

-- 5. FACT_FLIGHTS: Grain = 1 scheduled flight leg (7,079,061 rows in 2024)
CREATE TABLE FACT_FLIGHTS (
    FLIGHT_KEY              NUMBER(12)    NOT NULL,
    DATE_KEY                NUMBER(8)     NOT NULL,
    AIRLINE_KEY             NUMBER(5)     NOT NULL,
    ORIGIN_AIRPORT_KEY      NUMBER(6)     NOT NULL,
    DEST_AIRPORT_KEY        NUMBER(6)     NOT NULL,
    ROUTE_KEY               NUMBER(8)     NOT NULL,
    FLIGHT_DATE             DATE          NOT NULL,
    FLIGHT_NUMBER           VARCHAR2(10),
    TAIL_NUMBER             VARCHAR2(15),
    CRS_DEP_TIME_HHMM       VARCHAR2(4)   NOT NULL,
    CRS_DEP_HOUR            NUMBER(2)     NOT NULL,
    DEP_TIME_HHMM           VARCHAR2(4),
    CRS_ARR_TIME_HHMM       VARCHAR2(4)   NOT NULL,
    ARR_TIME_HHMM           VARCHAR2(4),
    DEP_TIME_BLK            VARCHAR2(15)  NOT NULL,
    ARR_TIME_BLK            VARCHAR2(15)  NOT NULL,
    DEP_DELAY_MIN           NUMBER(8,2),
    DEP_DELAY_POS_MIN       NUMBER(8,2),
    IS_DEP_DELAY_15         NUMBER(1),
    ARR_DELAY_MIN           NUMBER(8,2),
    ARR_DELAY_POS_MIN       NUMBER(8,2),
    IS_ARR_DELAY_15         NUMBER(1),
    IS_ON_TIME              NUMBER(1),
    IS_CANCELLED            NUMBER(1)     NOT NULL,
    CANCELLATION_CODE       VARCHAR2(2),
    CANCELLATION_REASON     VARCHAR2(30)  NOT NULL,
    IS_DIVERTED             NUMBER(1)     NOT NULL,
    FLIGHT_STATUS           VARCHAR2(20)  NOT NULL,
    DELAY_SEVERITY          VARCHAR2(25)  NOT NULL,
    IS_OVERNIGHT_SCHED      NUMBER(1)     NOT NULL,
    IS_OVERNIGHT_ACTUAL     NUMBER(1)     NOT NULL,
    HAS_2400_CLOCK          NUMBER(1)     NOT NULL,
    IS_EXTREME_DELAY        NUMBER(1)     NOT NULL,
    IS_VALID_SCHEDULE_FLAG  NUMBER(1)     NOT NULL,
    TAXI_OUT_MIN            NUMBER(6,2),
    TAXI_IN_MIN             NUMBER(6,2),
    CRS_ELAPSED_MIN         NUMBER(8,2),
    ACTUAL_ELAPSED_MIN      NUMBER(8,2),
    AIR_TIME_MIN            NUMBER(8,2),
    DISTANCE_MILES          NUMBER(8,2)   NOT NULL,
    CARRIER_DELAY_MIN       NUMBER(8,2),
    WEATHER_DELAY_MIN       NUMBER(8,2),
    NAS_DELAY_MIN           NUMBER(8,2),
    SECURITY_DELAY_MIN      NUMBER(8,2),
    LATE_AIRCRAFT_DELAY_MIN NUMBER(8,2),
    CREATED_AT              TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL
);
