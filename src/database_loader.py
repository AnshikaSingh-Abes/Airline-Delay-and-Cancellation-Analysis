"""
Phase 6: Reproducible Python-to-Oracle Data Warehouse Loader.

Loads cleaned Star Schema dimensions (`data/processed/dim_*.csv`) and the
7.08M-row fact Parquet file (`data/processed/fact_flights.parquet`) into Oracle
Database using `python-oracledb` in thin mode (no Oracle Instant Client needed).

Credentials are NEVER hardcoded; supply via environment variables:
  ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN

Supports `--dry-run` to validate schemas, row counts, and SQL batch payloads
without requiring a live Oracle database connection.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def _clean_records(df: pd.DataFrame) -> list[tuple]:
    """Convert DataFrame NaN/pd.NA into Python None for Oracle bind parameters."""
    obj_df = df.astype(object).where(pd.notna(df), None)
    return [tuple(row) for row in obj_df.itertuples(index=False, name=None)]


def load_dimensions(conn, dry_run: bool = False) -> dict[str, int]:
    """Idempotently load or merge all 4 dimension tables into Oracle."""
    dim_specs = [
        (
            "DIM_DATE",
            PROCESSED_DIR / "dim_date.csv",
            """
            MERGE INTO DIM_DATE tgt
            USING (SELECT :1 AS DATE_KEY, TO_DATE(:2, 'YYYY-MM-DD') AS FLIGHT_DATE,
                          :3 AS YEAR_NUM, :4 AS QUARTER_NUM, :5 AS MONTH_NUM,
                          :6 AS MONTH_NAME, :7 AS MONTH_ABBR, :8 AS DAY_OF_MONTH,
                          :9 AS DAY_OF_WEEK, :10 AS DAY_NAME, :11 AS IS_WEEKEND
                   FROM DUAL) src
            ON (tgt.DATE_KEY = src.DATE_KEY)
            WHEN NOT MATCHED THEN
                INSERT (DATE_KEY, FLIGHT_DATE, YEAR_NUM, QUARTER_NUM, MONTH_NUM,
                        MONTH_NAME, MONTH_ABBR, DAY_OF_MONTH, DAY_OF_WEEK, DAY_NAME, IS_WEEKEND)
                VALUES (src.DATE_KEY, src.FLIGHT_DATE, src.YEAR_NUM, src.QUARTER_NUM, src.MONTH_NUM,
                        src.MONTH_NAME, src.MONTH_ABBR, src.DAY_OF_MONTH, src.DAY_OF_WEEK, src.DAY_NAME, src.IS_WEEKEND)
            """,
        ),
        (
            "DIM_AIRLINE",
            PROCESSED_DIR / "dim_airline.csv",
            """
            MERGE INTO DIM_AIRLINE tgt
            USING (SELECT :1 AS AIRLINE_KEY, :2 AS AIRLINE_CODE, :3 AS DOT_AIRLINE_ID,
                          :4 AS IATA_CODE, :5 AS AIRLINE_NAME, :6 AS CARRIER_GROUP
                   FROM DUAL) src
            ON (tgt.AIRLINE_KEY = src.AIRLINE_KEY)
            WHEN MATCHED THEN
                UPDATE SET tgt.AIRLINE_NAME = src.AIRLINE_NAME, tgt.CARRIER_GROUP = src.CARRIER_GROUP
            WHEN NOT MATCHED THEN
                INSERT (AIRLINE_KEY, AIRLINE_CODE, DOT_AIRLINE_ID, IATA_CODE, AIRLINE_NAME, CARRIER_GROUP)
                VALUES (src.AIRLINE_KEY, src.AIRLINE_CODE, src.DOT_AIRLINE_ID, src.IATA_CODE, src.AIRLINE_NAME, src.CARRIER_GROUP)
            """,
        ),
        (
            "DIM_AIRPORT",
            PROCESSED_DIR / "dim_airport.csv",
            """
            MERGE INTO DIM_AIRPORT tgt
            USING (SELECT :1 AS AIRPORT_KEY, :2 AS AIRPORT_CODE, :3 AS DOT_AIRPORT_ID,
                          :4 AS CITY_NAME, :5 AS CITY_SHORT, :6 AS STATE_CODE,
                          :7 AS STATE_NAME, :8 AS WAC_CODE
                   FROM DUAL) src
            ON (tgt.AIRPORT_KEY = src.AIRPORT_KEY)
            WHEN NOT MATCHED THEN
                INSERT (AIRPORT_KEY, AIRPORT_CODE, DOT_AIRPORT_ID, CITY_NAME,
                        CITY_SHORT, STATE_CODE, STATE_NAME, WAC_CODE)
                VALUES (src.AIRPORT_KEY, src.AIRPORT_CODE, src.DOT_AIRPORT_ID, src.CITY_NAME,
                        src.CITY_SHORT, src.STATE_CODE, src.STATE_NAME, src.WAC_CODE)
            """,
        ),
        (
            "DIM_ROUTE",
            PROCESSED_DIR / "dim_route.csv",
            """
            MERGE INTO DIM_ROUTE tgt
            USING (SELECT :1 AS ROUTE_KEY, :2 AS ROUTE_CODE, :3 AS ORIGIN_AIRPORT_KEY,
                          :4 AS DEST_AIRPORT_KEY, :5 AS ORIGIN_CODE, :6 AS DEST_CODE,
                          :7 AS DISTANCE_MILES, :8 AS DISTANCE_GROUP
                   FROM DUAL) src
            ON (tgt.ROUTE_KEY = src.ROUTE_KEY)
            WHEN NOT MATCHED THEN
                INSERT (ROUTE_KEY, ROUTE_CODE, ORIGIN_AIRPORT_KEY, DEST_AIRPORT_KEY,
                        ORIGIN_CODE, DEST_CODE, DISTANCE_MILES, DISTANCE_GROUP)
                VALUES (src.ROUTE_KEY, src.ROUTE_CODE, src.ORIGIN_AIRPORT_KEY, src.DEST_AIRPORT_KEY,
                        src.ORIGIN_CODE, src.DEST_CODE, src.DISTANCE_MILES, src.DISTANCE_GROUP)
            """,
        ),
    ]

    loaded = {}
    for table_name, csv_path, merge_sql in dim_specs:
        df = pd.read_csv(csv_path)
        records = _clean_records(df)
        if dry_run:
            print(f"[DRY-RUN] {table_name}: validated {len(records):,} rows from {csv_path.name}")
        else:
            with conn.cursor() as cur:
                cur.executemany(merge_sql, records, batcherrors=False)
            conn.commit()
            print(f"[LOADED] {table_name}: {len(records):,} rows committed")
        loaded[table_name] = len(records)
    return loaded


FACT_INSERT_SQL = """
INSERT /*+ APPEND_VALUES */ INTO FACT_FLIGHTS (
    FLIGHT_KEY, DATE_KEY, AIRLINE_KEY, ORIGIN_AIRPORT_KEY, DEST_AIRPORT_KEY, ROUTE_KEY,
    FLIGHT_DATE, FLIGHT_NUMBER, TAIL_NUMBER, CRS_DEP_TIME_HHMM, CRS_DEP_HOUR,
    DEP_TIME_HHMM, CRS_ARR_TIME_HHMM, ARR_TIME_HHMM, DEP_TIME_BLK, ARR_TIME_BLK,
    DEP_DELAY_MIN, DEP_DELAY_POS_MIN, IS_DEP_DELAY_15, ARR_DELAY_MIN, ARR_DELAY_POS_MIN,
    IS_ARR_DELAY_15, IS_ON_TIME, IS_CANCELLED, CANCELLATION_CODE, CANCELLATION_REASON,
    IS_DIVERTED, FLIGHT_STATUS, DELAY_SEVERITY, IS_OVERNIGHT_SCHED, IS_OVERNIGHT_ACTUAL,
    HAS_2400_CLOCK, IS_EXTREME_DELAY, IS_VALID_SCHEDULE_FLAG, TAXI_OUT_MIN, TAXI_IN_MIN,
    CRS_ELAPSED_MIN, ACTUAL_ELAPSED_MIN, AIR_TIME_MIN, DISTANCE_MILES,
    CARRIER_DELAY_MIN, WEATHER_DELAY_MIN, NAS_DELAY_MIN, SECURITY_DELAY_MIN, LATE_AIRCRAFT_DELAY_MIN
) VALUES (
    :1, :2, :3, :4, :5, :6,
    TO_DATE(:7, 'YYYY-MM-DD'), :8, :9, :10, :11,
    :12, :13, :14, :15, :16,
    :17, :18, :19, :20, :21,
    :22, :23, :24, :25, :26,
    :27, :28, :29, :30, :31,
    :32, :33, :34, :35, :36,
    :37, :38, :39, :40,
    :41, :42, :43, :44, :45
)
"""


def load_fact_flights(conn, batch_size: int = 50_000, dry_run: bool = False) -> int:
    """Stream fact_flights.parquet into Oracle in transactional batches, avoiding duplicate FLIGHT_KEYs."""
    parquet_path = PROCESSED_DIR / "fact_flights.parquet"
    pf = pq.ParquetFile(parquet_path)

    existing_max_key = 0
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute("SELECT NVL(MAX(FLIGHT_KEY), 0) FROM FACT_FLIGHTS")
            existing_max_key = int(cur.fetchone()[0])

    total_loaded = 0
    for batch in pf.iter_batches(batch_size=batch_size):
        df = batch.to_pandas()
        if existing_max_key > 0:
            df = df[df["FLIGHT_KEY"] > existing_max_key]
        if df.empty:
            continue
        records = _clean_records(df)
        if dry_run:
            total_loaded += len(records)
        else:
            try:
                with conn.cursor() as cur:
                    cur.executemany(FACT_INSERT_SQL, records)
                conn.commit()
                total_loaded += len(records)
                if total_loaded % 500_000 == 0:
                    print(f"[LOADED] FACT_FLIGHTS: {total_loaded:,} rows committed...")
            except Exception:
                conn.rollback()
                raise

    if dry_run:
        print(f"[DRY-RUN] FACT_FLIGHTS: validated {total_loaded:,} rows across {pf.num_row_groups} Parquet row groups")
    else:
        print(f"[LOADED] FACT_FLIGHTS: {total_loaded:,} new rows committed")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="Load Star Schema data into Oracle Database.")
    parser.add_argument("--batch-size", type=int, default=50_000, help="Rows per Oracle commit batch")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate Parquet/CSV files and bind record payloads without connecting to Oracle",
    )
    args = parser.parse_args()
    if args.batch_size <= 0:
        raise ValueError(f"--batch-size must be positive, got {args.batch_size}")

    required_files = [
        PROCESSED_DIR / "dim_date.csv",
        PROCESSED_DIR / "dim_airline.csv",
        PROCESSED_DIR / "dim_airport.csv",
        PROCESSED_DIR / "dim_route.csv",
        PROCESSED_DIR / "fact_flights.parquet",
    ]
    missing = [str(p) for p in required_files if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing processed Star Schema files (run src/data_cleaning.py): {missing}")

    if args.dry_run:
        load_dimensions(None, dry_run=True)
        load_fact_flights(None, batch_size=args.batch_size, dry_run=True)
        return

    try:
        import oracledb
    except ImportError as exc:
        raise RuntimeError(
            "python-oracledb is required for live Oracle loading. Install with: pip install oracledb"
        ) from exc

    user = os.getenv("ORACLE_USER")
    password = os.getenv("ORACLE_PASSWORD")
    dsn = os.getenv("ORACLE_DSN")
    if not all([user, password, dsn]):
        raise EnvironmentError(
            "Missing Oracle connection env vars. Set ORACLE_USER, ORACLE_PASSWORD, and ORACLE_DSN."
        )

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        load_dimensions(conn, dry_run=False)
        load_fact_flights(conn, batch_size=args.batch_size, dry_run=False)


if __name__ == "__main__":
    main()
