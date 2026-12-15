"""
Phase 3: Reproducible Chunked Data Cleaning & Star Schema Builder.

Reads all 12 raw BTS 2024 monthly ZIP archives from `data/raw/` without
modifying them, applies business-aware cleaning rules across all 8 edge cases,
and exports a normalized Star Schema into `data/processed/`:
  - dim_date.csv
  - dim_airline.csv
  - dim_airport.csv
  - dim_route.csv
  - fact_flights.parquet
  - cleaning_metrics.json
"""

from __future__ import annotations

import json
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_validation import (
    CANCELLATION_REASON_MAP,
    classify_delay_severity,
    classify_flight_status,
    extract_dep_hour,
    format_hhmm_series,
    validate_chunk_invariants,
)

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
AIRLINE_LOOKUP_PATH = RAW_DIR / "airline_lookup_2024.csv"

SELECTED_RAW_COLS = [
    "Year",
    "Quarter",
    "Month",
    "DayofMonth",
    "DayOfWeek",
    "FlightDate",
    "Reporting_Airline",
    "DOT_ID_Reporting_Airline",
    "IATA_CODE_Reporting_Airline",
    "Tail_Number",
    "Flight_Number_Reporting_Airline",
    "OriginAirportID",
    "Origin",
    "OriginCityName",
    "OriginState",
    "OriginStateName",
    "OriginWac",
    "DestAirportID",
    "Dest",
    "DestCityName",
    "DestState",
    "DestStateName",
    "DestWac",
    "CRSDepTime",
    "DepTime",
    "DepDelay",
    "DepDelayMinutes",
    "DepDel15",
    "DepTimeBlk",
    "TaxiOut",
    "TaxiIn",
    "CRSArrTime",
    "ArrTime",
    "ArrDelay",
    "ArrDelayMinutes",
    "ArrDel15",
    "ArrTimeBlk",
    "Cancelled",
    "CancellationCode",
    "Diverted",
    "CRSElapsedTime",
    "ActualElapsedTime",
    "AirTime",
    "Distance",
    "DistanceGroup",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay",
]

DIM_SCAN_COLS = [
    "FlightDate",
    "Year",
    "Quarter",
    "Month",
    "DayofMonth",
    "DayOfWeek",
    "Reporting_Airline",
    "DOT_ID_Reporting_Airline",
    "IATA_CODE_Reporting_Airline",
    "OriginAirportID",
    "Origin",
    "OriginCityName",
    "OriginState",
    "OriginStateName",
    "OriginWac",
    "DestAirportID",
    "Dest",
    "DestCityName",
    "DestState",
    "DestStateName",
    "DestWac",
    "Distance",
    "DistanceGroup",
]

DAY_NAMES = {
    1: "Monday",
    2: "Tuesday",
    3: "Wednesday",
    4: "Thursday",
    5: "Friday",
    6: "Saturday",
    7: "Sunday",
}

MONTH_NAMES = {
    1: ("January", "Jan"),
    2: ("February", "Feb"),
    3: ("March", "Mar"),
    4: ("April", "Apr"),
    5: ("May", "May"),
    6: ("June", "Jun"),
    7: ("July", "Jul"),
    8: ("August", "Aug"),
    9: ("September", "Sep"),
    10: ("October", "Oct"),
    11: ("November", "Nov"),
    12: ("December", "Dec"),
}


def get_raw_zips() -> list[Path]:
    zips = sorted(
        RAW_DIR.glob("On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_*.zip"),
        key=lambda p: int(p.stem.split("_")[-1]),
    )
    if len(zips) != 12:
        raise FileNotFoundError(f"Expected 12 monthly 2024 ZIPs in {RAW_DIR}, found {len(zips)}")
    return zips


def build_dimensions(zip_files: list[Path], chunk_size: int = 350_000) -> dict:
    """
    Pass 1: Scan dimension columns across all 12 ZIPs to construct deterministic
    surrogate-keyed dimension tables (`dim_date`, `dim_airline`, `dim_airport`, `dim_route`).
    """
    date_rows: set[tuple] = set()
    airline_rows: set[tuple] = set()
    airport_rows: set[tuple] = set()
    route_rows: set[tuple] = set()

    for zp in zip_files:
        with zipfile.ZipFile(zp, "r") as zf:
            csv_name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
            with zf.open(csv_name) as fh:
                for chunk in pd.read_csv(fh, usecols=DIM_SCAN_COLS, chunksize=chunk_size, low_memory=False):
                    for tup in chunk[["FlightDate", "Year", "Quarter", "Month", "DayofMonth", "DayOfWeek"]].drop_duplicates().itertuples(index=False, name=None):
                        date_rows.add(tup)
                    for tup in chunk[["Reporting_Airline", "DOT_ID_Reporting_Airline", "IATA_CODE_Reporting_Airline"]].drop_duplicates().itertuples(index=False, name=None):
                        airline_rows.add(tup)
                    for tup in chunk[["OriginAirportID", "Origin", "OriginCityName", "OriginState", "OriginStateName", "OriginWac"]].drop_duplicates().itertuples(index=False, name=None):
                        airport_rows.add(tup)
                    for tup in chunk[["DestAirportID", "Dest", "DestCityName", "DestState", "DestStateName", "DestWac"]].drop_duplicates().itertuples(index=False, name=None):
                        airport_rows.add(tup)
                    for tup in chunk[["Origin", "Dest", "Distance", "DistanceGroup"]].drop_duplicates().itertuples(index=False, name=None):
                        route_rows.add(tup)

    # 1. DIM_DATE
    dim_date = pd.DataFrame(
        sorted(date_rows, key=lambda x: x[0]),
        columns=["FLIGHT_DATE", "YEAR_NUM", "QUARTER_NUM", "MONTH_NUM", "DAY_OF_MONTH", "DAY_OF_WEEK"],
    )
    dim_date["DATE_KEY"] = dim_date["FLIGHT_DATE"].str.replace("-", "", regex=False).astype(int)
    dim_date["MONTH_NAME"] = dim_date["MONTH_NUM"].map(lambda m: MONTH_NAMES[int(m)][0])
    dim_date["MONTH_ABBR"] = dim_date["MONTH_NUM"].map(lambda m: MONTH_NAMES[int(m)][1])
    dim_date["DAY_NAME"] = dim_date["DAY_OF_WEEK"].map(lambda d: DAY_NAMES[int(d)])
    dim_date["IS_WEEKEND"] = dim_date["DAY_OF_WEEK"].isin([6, 7]).astype(int)
    dim_date = dim_date[
        [
            "DATE_KEY",
            "FLIGHT_DATE",
            "YEAR_NUM",
            "QUARTER_NUM",
            "MONTH_NUM",
            "MONTH_NAME",
            "MONTH_ABBR",
            "DAY_OF_MONTH",
            "DAY_OF_WEEK",
            "DAY_NAME",
            "IS_WEEKEND",
        ]
    ]

    # 2. DIM_AIRLINE (enriched with verified 2024 DOT carrier names)
    lookup_df = pd.read_csv(AIRLINE_LOOKUP_PATH)
    dim_airline = pd.DataFrame(
        sorted(airline_rows, key=lambda x: x[0]),
        columns=["AIRLINE_CODE", "DOT_AIRLINE_ID", "IATA_CODE"],
    )
    dim_airline = dim_airline.merge(
        lookup_df[["Code", "AirlineName", "CarrierGroup"]],
        left_on="AIRLINE_CODE",
        right_on="Code",
        how="left",
    ).drop(columns=["Code"])
    dim_airline["AIRLINE_NAME"] = dim_airline["AirlineName"].fillna(dim_airline["AIRLINE_CODE"])
    dim_airline["CARRIER_GROUP"] = dim_airline["CarrierGroup"].fillna("Unknown")
    dim_airline = dim_airline.drop(columns=["AirlineName", "CarrierGroup"])
    dim_airline.insert(0, "AIRLINE_KEY", range(1, len(dim_airline) + 1))

    # 3. DIM_AIRPORT (role-playing for Origin & Destination)
    dim_airport = pd.DataFrame(
        sorted(airport_rows, key=lambda x: x[1]),
        columns=["DOT_AIRPORT_ID", "AIRPORT_CODE", "CITY_NAME", "STATE_CODE", "STATE_NAME", "WAC_CODE"],
    ).drop_duplicates(subset=["AIRPORT_CODE"]).reset_index(drop=True)
    dim_airport.insert(0, "AIRPORT_KEY", range(1, len(dim_airport) + 1))
    dim_airport["CITY_SHORT"] = dim_airport["CITY_NAME"].str.split(",").str[0].str.strip()
    dim_airport = dim_airport[
        [
            "AIRPORT_KEY",
            "AIRPORT_CODE",
            "DOT_AIRPORT_ID",
            "CITY_NAME",
            "CITY_SHORT",
            "STATE_CODE",
            "STATE_NAME",
            "WAC_CODE",
        ]
    ]

    airport_key_map = dict(zip(dim_airport["AIRPORT_CODE"], dim_airport["AIRPORT_KEY"]))

    # 4. DIM_ROUTE
    dim_route = pd.DataFrame(
        sorted(route_rows, key=lambda x: (x[0], x[1])),
        columns=["ORIGIN_CODE", "DEST_CODE", "DISTANCE_MILES", "DISTANCE_GROUP"],
    ).drop_duplicates(subset=["ORIGIN_CODE", "DEST_CODE"]).reset_index(drop=True)
    dim_route["ROUTE_CODE"] = dim_route["ORIGIN_CODE"] + "-" + dim_route["DEST_CODE"]
    dim_route["ORIGIN_AIRPORT_KEY"] = dim_route["ORIGIN_CODE"].map(airport_key_map)
    dim_route["DEST_AIRPORT_KEY"] = dim_route["DEST_CODE"].map(airport_key_map)
    dim_route.insert(0, "ROUTE_KEY", range(1, len(dim_route) + 1))
    dim_route = dim_route[
        [
            "ROUTE_KEY",
            "ROUTE_CODE",
            "ORIGIN_AIRPORT_KEY",
            "DEST_AIRPORT_KEY",
            "ORIGIN_CODE",
            "DEST_CODE",
            "DISTANCE_MILES",
            "DISTANCE_GROUP",
        ]
    ]

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dim_date.to_csv(PROCESSED_DIR / "dim_date.csv", index=False)
    dim_airline.to_csv(PROCESSED_DIR / "dim_airline.csv", index=False)
    dim_airport.to_csv(PROCESSED_DIR / "dim_airport.csv", index=False)
    dim_route.to_csv(PROCESSED_DIR / "dim_route.csv", index=False)

    print(
        f"[Pass 1] Dimensions built: DIM_DATE={len(dim_date)}, "
        f"DIM_AIRLINE={len(dim_airline)}, DIM_AIRPORT={len(dim_airport)}, DIM_ROUTE={len(dim_route)}"
    )

    return {
        "date_key_map": dict(zip(dim_date["FLIGHT_DATE"], dim_date["DATE_KEY"])),
        "airline_key_map": dict(zip(dim_airline["AIRLINE_CODE"], dim_airline["AIRLINE_KEY"])),
        "airport_key_map": airport_key_map,
        "route_key_map": dict(zip(dim_route["ROUTE_CODE"], dim_route["ROUTE_KEY"])),
        "counts": {
            "dim_date": len(dim_date),
            "dim_airline": len(dim_airline),
            "dim_airport": len(dim_airport),
            "dim_route": len(dim_route),
        },
    }


def clean_chunk(
    chunk: pd.DataFrame,
    dims: dict,
    flight_key_start: int,
) -> tuple[pd.DataFrame, dict]:
    """Clean and transform one chunk of raw BTS flight rows into FACT_FLIGHTS schema."""
    df = chunk.copy()

    # Standardize string fields
    for col in ["Reporting_Airline", "Origin", "Dest", "Tail_Number", "CancellationCode", "DepTimeBlk", "ArrTimeBlk"]:
        df[col] = df[col].astype("string").str.strip()

    df["Reporting_Airline"] = df["Reporting_Airline"].str.upper()
    df["Origin"] = df["Origin"].str.upper()
    df["Dest"] = df["Dest"].str.upper()
    df["CancellationCode"] = df["CancellationCode"].str.upper()

    # Date validation (must parse strictly inside 2024)
    parsed_dt = pd.to_datetime(df["FlightDate"], format="%Y-%m-%d", errors="coerce")
    invalid_date_mask = parsed_dt.isna() | (parsed_dt.dt.year != 2024)
    if invalid_date_mask.any():
        df = df.loc[~invalid_date_mask].copy()

    # Surrogate foreign keys
    date_key = df["FlightDate"].map(dims["date_key_map"]).astype("int32")
    airline_key = df["Reporting_Airline"].map(dims["airline_key_map"]).astype("int16")
    origin_key = df["Origin"].map(dims["airport_key_map"]).astype("int16")
    dest_key = df["Dest"].map(dims["airport_key_map"]).astype("int16")
    route_code = df["Origin"].astype(str) + "-" + df["Dest"].astype(str)
    route_key = route_code.map(dims["route_key_map"]).astype("int32")

    # Flight number (preserve 1 missing value cleanly as nullable string)
    flight_num = (
        df["Flight_Number_Reporting_Airline"]
        .round()
        .astype("Int64")
        .astype("string")
    )

    # Scheduled & actual HHMM formatting (preserves '2400' cleanly)
    crs_dep_hhmm = format_hhmm_series(df["CRSDepTime"])
    dep_hhmm = format_hhmm_series(df["DepTime"])
    crs_arr_hhmm = format_hhmm_series(df["CRSArrTime"])
    arr_hhmm = format_hhmm_series(df["ArrTime"])
    crs_dep_hour = extract_dep_hour(crs_dep_hhmm)

    has_2400 = (
        (crs_dep_hhmm == "2400").fillna(False)
        | (dep_hhmm == "2400").fillna(False)
        | (crs_arr_hhmm == "2400").fillna(False)
        | (arr_hhmm == "2400").fillna(False)
    ).astype("int8")

    # Overnight flags
    crs_dep_num = pd.to_numeric(df["CRSDepTime"], errors="coerce")
    crs_arr_num = pd.to_numeric(df["CRSArrTime"], errors="coerce")
    dep_num = pd.to_numeric(df["DepTime"], errors="coerce")
    arr_num = pd.to_numeric(df["ArrTime"], errors="coerce")

    is_overnight_sched = (
        crs_dep_num.notna() & crs_arr_num.notna() & (crs_arr_num < crs_dep_num)
    ).astype("int8")
    is_overnight_actual = (
        dep_num.notna() & arr_num.notna() & (arr_num < dep_num)
    ).astype("int8")

    # Operational indicators
    is_cancelled = df["Cancelled"].fillna(0).astype("int8")
    is_diverted = df["Diverted"].fillna(0).astype("int8")
    flight_status = classify_flight_status(is_cancelled, is_diverted)

    # Business-aware arrival & departure delays (preserve negative delays & NULLs on cancelled/diverted)
    dep_delay = df["DepDelay"].astype("float32")
    dep_delay_pos = df["DepDelayMinutes"].astype("float32")
    is_dep_del15 = df["DepDel15"].astype("float32")

    arr_delay = df["ArrDelay"].astype("float32")
    arr_delay_pos = df["ArrDelayMinutes"].astype("float32")
    is_arr_del15 = df["ArrDel15"].astype("float32")

    # Enforce: cancelled flights NEVER carry arrival delay; diverted flights follow BTS NULL arrival delay
    arr_delay = arr_delay.where(flight_status == "Completed", np.nan)
    arr_delay_pos = arr_delay_pos.where(flight_status == "Completed", np.nan)
    is_arr_del15 = is_arr_del15.where(flight_status == "Completed", np.nan)

    is_on_time = pd.Series(np.nan, index=df.index, dtype="float32")
    completed_valid_arr = (flight_status == "Completed") & arr_delay.notna()
    is_on_time.loc[completed_valid_arr] = (arr_delay.loc[completed_valid_arr] < 15).astype("float32")

    delay_severity = classify_delay_severity(arr_delay, flight_status)

    is_extreme_delay = (
        ((arr_delay >= 180).fillna(False)) | ((dep_delay >= 180).fillna(False))
    ).astype("int8")

    # Cancellation reason label
    canc_code = df["CancellationCode"].where(is_cancelled == 1, pd.NA)
    canc_reason = canc_code.map(CANCELLATION_REASON_MAP).astype("string")
    canc_reason = canc_reason.fillna("Not Cancelled")

    # Schedule validity flag (flags negative/null CRSElapsedTime or missing FlightNumber without dropping leg)
    is_valid_sched = (
        df["Flight_Number_Reporting_Airline"].notna()
        & df["CRSElapsedTime"].notna()
        & (df["CRSElapsedTime"] > 0)
        & (df["Distance"] > 0)
    ).astype("int8")

    cleaned = pd.DataFrame(
        {
            "FLIGHT_KEY": np.arange(flight_key_start, flight_key_start + len(df), dtype=np.int64),
            "DATE_KEY": date_key.to_numpy(),
            "AIRLINE_KEY": airline_key.to_numpy(),
            "ORIGIN_AIRPORT_KEY": origin_key.to_numpy(),
            "DEST_AIRPORT_KEY": dest_key.to_numpy(),
            "ROUTE_KEY": route_key.to_numpy(),
            "FLIGHT_DATE": df["FlightDate"].astype("string").to_numpy(),
            "FLIGHT_NUMBER": flight_num.to_numpy(),
            "TAIL_NUMBER": df["Tail_Number"].to_numpy(),
            "CRS_DEP_TIME_HHMM": crs_dep_hhmm.to_numpy(),
            "CRS_DEP_HOUR": crs_dep_hour.to_numpy(),
            "DEP_TIME_HHMM": dep_hhmm.to_numpy(),
            "CRS_ARR_TIME_HHMM": crs_arr_hhmm.to_numpy(),
            "ARR_TIME_HHMM": arr_hhmm.to_numpy(),
            "DEP_TIME_BLK": df["DepTimeBlk"].to_numpy(),
            "ARR_TIME_BLK": df["ArrTimeBlk"].to_numpy(),
            "DEP_DELAY_MIN": dep_delay.to_numpy(),
            "DEP_DELAY_POS_MIN": dep_delay_pos.to_numpy(),
            "IS_DEP_DELAY_15": is_dep_del15.to_numpy(),
            "ARR_DELAY_MIN": arr_delay.to_numpy(),
            "ARR_DELAY_POS_MIN": arr_delay_pos.to_numpy(),
            "IS_ARR_DELAY_15": is_arr_del15.to_numpy(),
            "IS_ON_TIME": is_on_time.to_numpy(),
            "IS_CANCELLED": is_cancelled.to_numpy(),
            "CANCELLATION_CODE": canc_code.to_numpy(),
            "CANCELLATION_REASON": canc_reason.to_numpy(),
            "IS_DIVERTED": is_diverted.to_numpy(),
            "FLIGHT_STATUS": flight_status.to_numpy(),
            "DELAY_SEVERITY": delay_severity.to_numpy(),
            "IS_OVERNIGHT_SCHED": is_overnight_sched.to_numpy(),
            "IS_OVERNIGHT_ACTUAL": is_overnight_actual.to_numpy(),
            "HAS_2400_CLOCK": has_2400.to_numpy(),
            "IS_EXTREME_DELAY": is_extreme_delay.to_numpy(),
            "IS_VALID_SCHEDULE_FLAG": is_valid_sched.to_numpy(),
            "TAXI_OUT_MIN": df["TaxiOut"].astype("float32").to_numpy(),
            "TAXI_IN_MIN": df["TaxiIn"].astype("float32").to_numpy(),
            "CRS_ELAPSED_MIN": df["CRSElapsedTime"].astype("float32").to_numpy(),
            "ACTUAL_ELAPSED_MIN": df["ActualElapsedTime"].astype("float32").to_numpy(),
            "AIR_TIME_MIN": df["AirTime"].astype("float32").to_numpy(),
            "DISTANCE_MILES": df["Distance"].astype("float32").to_numpy(),
            "CARRIER_DELAY_MIN": df["CarrierDelay"].astype("float32").to_numpy(),
            "WEATHER_DELAY_MIN": df["WeatherDelay"].astype("float32").to_numpy(),
            "NAS_DELAY_MIN": df["NASDelay"].astype("float32").to_numpy(),
            "SECURITY_DELAY_MIN": df["SecurityDelay"].astype("float32").to_numpy(),
            "LATE_AIRCRAFT_DELAY_MIN": df["LateAircraftDelay"].astype("float32").to_numpy(),
        }
    )

    chunk_stats = validate_chunk_invariants(cleaned)
    chunk_stats["invalid_dates_dropped"] = int(invalid_date_mask.sum())
    chunk_stats["overnight_sched_rows"] = int((cleaned["IS_OVERNIGHT_SCHED"] == 1).sum())
    chunk_stats["overnight_actual_rows"] = int((cleaned["IS_OVERNIGHT_ACTUAL"] == 1).sum())
    chunk_stats["clock_2400_rows"] = int((cleaned["HAS_2400_CLOCK"] == 1).sum())
    chunk_stats["extreme_delay_rows"] = int((cleaned["IS_EXTREME_DELAY"] == 1).sum())
    chunk_stats["flagged_schedule_anomalies"] = int((cleaned["IS_VALID_SCHEDULE_FLAG"] == 0).sum())
    return cleaned, chunk_stats


FACT_ARROW_SCHEMA = pa.schema(
    [
        ("FLIGHT_KEY", pa.int64()),
        ("DATE_KEY", pa.int32()),
        ("AIRLINE_KEY", pa.int16()),
        ("ORIGIN_AIRPORT_KEY", pa.int16()),
        ("DEST_AIRPORT_KEY", pa.int16()),
        ("ROUTE_KEY", pa.int32()),
        ("FLIGHT_DATE", pa.string()),
        ("FLIGHT_NUMBER", pa.string()),
        ("TAIL_NUMBER", pa.string()),
        ("CRS_DEP_TIME_HHMM", pa.string()),
        ("CRS_DEP_HOUR", pa.int8()),
        ("DEP_TIME_HHMM", pa.string()),
        ("CRS_ARR_TIME_HHMM", pa.string()),
        ("ARR_TIME_HHMM", pa.string()),
        ("DEP_TIME_BLK", pa.string()),
        ("ARR_TIME_BLK", pa.string()),
        ("DEP_DELAY_MIN", pa.float32()),
        ("DEP_DELAY_POS_MIN", pa.float32()),
        ("IS_DEP_DELAY_15", pa.float32()),
        ("ARR_DELAY_MIN", pa.float32()),
        ("ARR_DELAY_POS_MIN", pa.float32()),
        ("IS_ARR_DELAY_15", pa.float32()),
        ("IS_ON_TIME", pa.float32()),
        ("IS_CANCELLED", pa.int8()),
        ("CANCELLATION_CODE", pa.string()),
        ("CANCELLATION_REASON", pa.string()),
        ("IS_DIVERTED", pa.int8()),
        ("FLIGHT_STATUS", pa.string()),
        ("DELAY_SEVERITY", pa.string()),
        ("IS_OVERNIGHT_SCHED", pa.int8()),
        ("IS_OVERNIGHT_ACTUAL", pa.int8()),
        ("HAS_2400_CLOCK", pa.int8()),
        ("IS_EXTREME_DELAY", pa.int8()),
        ("IS_VALID_SCHEDULE_FLAG", pa.int8()),
        ("TAXI_OUT_MIN", pa.float32()),
        ("TAXI_IN_MIN", pa.float32()),
        ("CRS_ELAPSED_MIN", pa.float32()),
        ("ACTUAL_ELAPSED_MIN", pa.float32()),
        ("AIR_TIME_MIN", pa.float32()),
        ("DISTANCE_MILES", pa.float32()),
        ("CARRIER_DELAY_MIN", pa.float32()),
        ("WEATHER_DELAY_MIN", pa.float32()),
        ("NAS_DELAY_MIN", pa.float32()),
        ("SECURITY_DELAY_MIN", pa.float32()),
        ("LATE_AIRCRAFT_DELAY_MIN", pa.float32()),
    ]
)


def run_cleaning_pipeline(chunk_size: int = 300_000) -> dict:
    zip_files = get_raw_zips()
    dims = build_dimensions(zip_files, chunk_size=chunk_size)

    parquet_path = PROCESSED_DIR / "fact_flights.parquet"
    tmp_parquet = PROCESSED_DIR / "fact_flights.parquet.tmp"
    if tmp_parquet.exists():
        tmp_parquet.unlink()

    seen_hashes: set[int] = set()
    raw_row_count = 0
    cleaned_row_count = 0
    exact_dups_removed = 0
    totals: Counter[str] = Counter()
    flight_key_cursor = 1

    writer = pq.ParquetWriter(tmp_parquet, FACT_ARROW_SCHEMA, compression="snappy")
    try:
        for zp in zip_files:
            month_num = int(zp.stem.split("_")[-1])
            with zipfile.ZipFile(zp, "r") as zf:
                csv_name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
                with zf.open(csv_name) as fh:
                    for chunk in pd.read_csv(
                        fh, usecols=SELECTED_RAW_COLS, chunksize=chunk_size, low_memory=False
                    ):
                        raw_row_count += len(chunk)

                        # Cross-chunk exact duplicate guard on all selected raw columns
                        row_hashes = pd.util.hash_pandas_object(chunk, index=False).to_numpy()
                        keep_mask = np.ones(len(chunk), dtype=bool)
                        for idx_i, h in enumerate(row_hashes):
                            hi = int(h)
                            if hi in seen_hashes:
                                keep_mask[idx_i] = False
                                exact_dups_removed += 1
                            else:
                                seen_hashes.add(hi)
                        if not keep_mask.all():
                            chunk = chunk.loc[keep_mask].copy()

                        cleaned_chunk, cstats = clean_chunk(chunk, dims, flight_key_cursor)
                        flight_key_cursor += len(cleaned_chunk)
                        cleaned_row_count += len(cleaned_chunk)
                        for k, v in cstats.items():
                            totals[k] += v

                        table = pa.Table.from_pandas(
                            cleaned_chunk, schema=FACT_ARROW_SCHEMA, preserve_index=False
                        )
                        writer.write_table(table)

            print(
                f"[Pass 2] Cleaned Month {month_num:02d}/2024 | "
                f"cumulative cleaned rows: {cleaned_row_count:,}"
            )
    finally:
        writer.close()

    tmp_parquet.replace(parquet_path)

    metrics = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "raw_row_count": raw_row_count,
        "cleaned_row_count": cleaned_row_count,
        "exact_duplicates_removed": exact_dups_removed,
        "invalid_dates_dropped": totals["invalid_dates_dropped"],
        "dimension_counts": dims["counts"],
        "fact_columns": len(FACT_ARROW_SCHEMA),
        "fact_parquet_size_bytes": parquet_path.stat().st_size,
        "edge_case_counts": {
            "completed_rows": totals["completed_rows"],
            "cancelled_rows": totals["cancelled_rows"],
            "diverted_rows": totals["diverted_rows"],
            "negative_arr_delays": totals["negative_arr_delays"],
            "negative_dep_delays": totals["negative_dep_delays"],
            "overnight_sched_rows": totals["overnight_sched_rows"],
            "overnight_actual_rows": totals["overnight_actual_rows"],
            "clock_2400_rows": totals["clock_2400_rows"],
            "extreme_delay_rows": totals["extreme_delay_rows"],
            "flagged_schedule_anomalies": totals["flagged_schedule_anomalies"],
        },
    }

    metrics_path = PROCESSED_DIR / "cleaning_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)

    print(
        f"\nCleaning complete: {cleaned_row_count:,} rows -> {parquet_path} "
        f"({parquet_path.stat().st_size / (1024 * 1024):.2f} MB)"
    )
    return metrics


if __name__ == "__main__":
    run_cleaning_pipeline()
