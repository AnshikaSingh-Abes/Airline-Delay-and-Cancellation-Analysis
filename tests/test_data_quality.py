"""
Phase 4: Automated Data Quality & Edge-Case Pytest Suite.

Covers:
  1. Unit tests for all 8 special edge cases (`clean_chunk` & `data_validation`).
  2. Integration tests verifying the processed Star Schema tables in `data/processed/`
     (exact row counts, referential integrity, non-null FKs, negative delay
      preservation, cancelled flight rules, and zero duplicates).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import clean_chunk
from src.data_validation import (
    classify_delay_severity,
    classify_flight_status,
    extract_dep_hour,
    format_hhmm_series,
)

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def _sample_dims() -> dict:
    return {
        "date_key_map": {"2024-07-05": 20240705, "2024-07-06": 20240706},
        "airline_key_map": {"AA": 2, "HA": 8},
        "airport_key_map": {"AUS": 10, "MIA": 20, "HNL": 30, "LAX": 40},
        "route_key_map": {"AUS-MIA": 100, "HNL-LAX": 200},
    }


def test_edge_cases_unit_cleaning() -> None:
    """Verify all 8 edge cases behave identically to business rules on a synthetic batch."""
    raw_df = pd.DataFrame(
        [
            # 1. Cancelled flight with missing DepTime & ArrTime
            {
                "FlightDate": "2024-07-05", "Reporting_Airline": "AA", "Flight_Number_Reporting_Airline": 101,
                "Tail_Number": None, "Origin": "AUS", "Dest": "MIA", "CRSDepTime": 900, "DepTime": np.nan,
                "DepDelay": np.nan, "DepDelayMinutes": np.nan, "DepDel15": np.nan, "DepTimeBlk": "0900-0959",
                "CRSArrTime": 1230, "ArrTime": np.nan, "ArrDelay": np.nan, "ArrDelayMinutes": np.nan,
                "ArrDel15": np.nan, "ArrTimeBlk": "1200-1259", "Cancelled": 1.0, "CancellationCode": "B",
                "Diverted": 0.0, "TaxiOut": np.nan, "TaxiIn": np.nan, "CRSElapsedTime": 150.0,
                "ActualElapsedTime": np.nan, "AirTime": np.nan, "Distance": 1100.0,
                "CarrierDelay": np.nan, "WeatherDelay": np.nan, "NASDelay": np.nan, "SecurityDelay": np.nan,
                "LateAircraftDelay": np.nan,
            },
            # 2. Early arrival (negative delays) & overnight 2400 clock
            {
                "FlightDate": "2024-07-05", "Reporting_Airline": "HA", "Flight_Number_Reporting_Airline": 202,
                "Tail_Number": "N380HA", "Origin": "HNL", "Dest": "LAX", "CRSDepTime": 2400, "DepTime": 2350.0,
                "DepDelay": -10.0, "DepDelayMinutes": 0.0, "DepDel15": 0.0, "DepTimeBlk": "0001-0559",
                "CRSArrTime": 730, "ArrTime": 710.0, "ArrDelay": -20.0, "ArrDelayMinutes": 0.0,
                "ArrDel15": 0.0, "ArrTimeBlk": "0700-0759", "Cancelled": 0.0, "CancellationCode": None,
                "Diverted": 0.0, "TaxiOut": 12.0, "TaxiIn": 6.0, "CRSElapsedTime": 330.0,
                "ActualElapsedTime": 320.0, "AirTime": 302.0, "Distance": 2556.0,
                "CarrierDelay": np.nan, "WeatherDelay": np.nan, "NASDelay": np.nan, "SecurityDelay": np.nan,
                "LateAircraftDelay": np.nan,
            },
            # 3. Diverted flight with ArrTime present but ArrDelay missing
            {
                "FlightDate": "2024-07-06", "Reporting_Airline": "AA", "Flight_Number_Reporting_Airline": 303,
                "Tail_Number": "N999AA", "Origin": "AUS", "Dest": "MIA", "CRSDepTime": 1400, "DepTime": 1410.0,
                "DepDelay": 10.0, "DepDelayMinutes": 10.0, "DepDel15": 0.0, "DepTimeBlk": "1400-1459",
                "CRSArrTime": 1730, "ArrTime": 1950.0, "ArrDelay": np.nan, "ArrDelayMinutes": np.nan,
                "ArrDel15": np.nan, "ArrTimeBlk": "1700-1759", "Cancelled": 0.0, "CancellationCode": None,
                "Diverted": 1.0, "TaxiOut": 15.0, "TaxiIn": 8.0, "CRSElapsedTime": 150.0,
                "ActualElapsedTime": np.nan, "AirTime": np.nan, "Distance": 1100.0,
                "CarrierDelay": np.nan, "WeatherDelay": np.nan, "NASDelay": np.nan, "SecurityDelay": np.nan,
                "LateAircraftDelay": np.nan,
            },
            # 4. Extreme delay & flagged negative CRSElapsedTime
            {
                "FlightDate": "2024-07-06", "Reporting_Airline": "AA", "Flight_Number_Reporting_Airline": np.nan,
                "Tail_Number": "N888AA", "Origin": "AUS", "Dest": "MIA", "CRSDepTime": 2200, "DepTime": 2300.0,
                "DepDelay": 240.0, "DepDelayMinutes": 240.0, "DepDel15": 1.0, "DepTimeBlk": "2200-2259",
                "CRSArrTime": 130, "ArrTime": 230.0, "ArrDelay": 245.0, "ArrDelayMinutes": 245.0,
                "ArrDel15": 1.0, "ArrTimeBlk": "0001-0559", "Cancelled": 0.0, "CancellationCode": None,
                "Diverted": 0.0, "TaxiOut": 15.0, "TaxiIn": 5.0, "CRSElapsedTime": -10.0,
                "ActualElapsedTime": 150.0, "AirTime": 130.0, "Distance": 1100.0,
                "CarrierDelay": 245.0, "WeatherDelay": 0.0, "NASDelay": 0.0, "SecurityDelay": 0.0,
                "LateAircraftDelay": 0.0,
            },
        ]
    )

    cleaned, stats = clean_chunk(raw_df, _sample_dims(), flight_key_start=1)
    assert len(cleaned) == 4
    # Cancelled kept with NULL arrival delay
    assert cleaned.loc[0, "FLIGHT_STATUS"] == "Cancelled"
    assert pd.isna(cleaned.loc[0, "ARR_DELAY_MIN"])
    assert cleaned.loc[0, "CANCELLATION_REASON"] == "Weather"
    # Negative delays preserved & 2400 normalized to hour 0
    assert cleaned.loc[1, "ARR_DELAY_MIN"] == -20.0
    assert cleaned.loc[1, "CRS_DEP_TIME_HHMM"] == "2400"
    assert cleaned.loc[1, "CRS_DEP_HOUR"] == 0
    assert cleaned.loc[1, "HAS_2400_CLOCK"] == 1
    assert cleaned.loc[1, "IS_OVERNIGHT_SCHED"] == 1
    assert cleaned.loc[1, "DELAY_SEVERITY"] == "Early (<0m)"
    # Diverted classified properly
    assert cleaned.loc[2, "FLIGHT_STATUS"] == "Diverted"
    assert pd.isna(cleaned.loc[2, "ARR_DELAY_MIN"])
    # Extreme delay & schedule anomaly flagged without dropping flight
    assert cleaned.loc[3, "IS_EXTREME_DELAY"] == 1
    assert cleaned.loc[3, "IS_VALID_SCHEDULE_FLAG"] == 0
    assert stats["flagged_schedule_anomalies"] == 1


def test_hhmm_and_status_helpers() -> None:
    s = pd.Series([5.0, 615.0, 2400.0, 2599.0, np.nan])
    fmt = format_hhmm_series(s)
    assert list(fmt.fillna("NA")) == ["0005", "0615", "2400", "NA", "NA"]
    hrs = extract_dep_hour(fmt)
    assert int(hrs.iloc[0]) == 0
    assert int(hrs.iloc[1]) == 6
    assert int(hrs.iloc[2]) == 0

    status = classify_flight_status(pd.Series([0, 1, 0]), pd.Series([0, 0, 1]))
    assert list(status) == ["Completed", "Cancelled", "Diverted"]

    sev = classify_delay_severity(pd.Series([-5.0, 10.0, 20.0, 60.0, 180.0, np.nan]), pd.Series(["Completed"] * 5 + ["Cancelled"]))
    assert list(sev) == ["Early (<0m)", "On Time (0-14m)", "Minor (15-44m)", "Moderate (45-119m)", "Severe (120m+)", "Not Applicable"]


def test_processed_star_schema_integrity() -> None:
    """Integration test against actual cleaned Star Schema outputs in data/processed/."""
    metrics_path = PROCESSED_DIR / "cleaning_metrics.json"
    parquet_path = PROCESSED_DIR / "fact_flights.parquet"
    if not parquet_path.exists():
        pytest.skip("fact_flights.parquet not found; run src/data_cleaning.py first")

    with open(metrics_path, "r", encoding="utf-8") as fh:
        metrics = json.load(fh)

    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    dim_airline = pd.read_csv(PROCESSED_DIR / "dim_airline.csv")
    dim_airport = pd.read_csv(PROCESSED_DIR / "dim_airport.csv")
    dim_route = pd.read_csv(PROCESSED_DIR / "dim_route.csv")

    assert len(dim_date) == 366
    assert len(dim_airline) == 15
    assert len(dim_airport) == 348
    assert len(dim_route) == 6805
    assert dim_airline["AIRLINE_NAME"].isna().sum() == 0

    pf = pq.ParquetFile(parquet_path)
    assert pf.metadata.num_rows == 7_079_061
    assert metrics["raw_row_count"] == 7_079_061
    assert metrics["cleaned_row_count"] == 7_079_061
    assert metrics["exact_duplicates_removed"] == 0

    # Verify FKs, nulls, and invariants via streaming Parquet batches (low RAM, clean teardown)
    cols = [
        "FLIGHT_KEY",
        "DATE_KEY",
        "AIRLINE_KEY",
        "ORIGIN_AIRPORT_KEY",
        "DEST_AIRPORT_KEY",
        "ROUTE_KEY",
        "IS_CANCELLED",
        "IS_DIVERTED",
        "ARR_DELAY_MIN",
        "CRS_DEP_HOUR",
    ]
    valid_dates = set(dim_date["DATE_KEY"])
    valid_airlines = set(dim_airline["AIRLINE_KEY"])
    valid_airports = set(dim_airport["AIRPORT_KEY"])
    valid_routes = set(dim_route["ROUTE_KEY"])

    total_rows = 0
    neg_arr = 0
    canc_rows = 0
    div_rows = 0
    prev_max_key = 0

    for batch in pf.iter_batches(batch_size=500_000, columns=cols, use_threads=False):
        b = batch.to_pandas()
        total_rows += len(b)
        assert b["FLIGHT_KEY"].is_monotonic_increasing
        assert int(b["FLIGHT_KEY"].iloc[0]) > prev_max_key
        prev_max_key = int(b["FLIGHT_KEY"].iloc[-1])

        assert set(b["DATE_KEY"].unique()).issubset(valid_dates)
        assert set(b["AIRLINE_KEY"].unique()).issubset(valid_airlines)
        assert set(b["ORIGIN_AIRPORT_KEY"].unique()).issubset(valid_airports)
        assert set(b["DEST_AIRPORT_KEY"].unique()).issubset(valid_airports)
        assert set(b["ROUTE_KEY"].unique()).issubset(valid_routes)

        assert ((b["IS_CANCELLED"] == 1) & b["ARR_DELAY_MIN"].notna()).sum() == 0
        assert ((b["IS_DIVERTED"] == 1) & b["ARR_DELAY_MIN"].notna()).sum() == 0
        assert ((b["IS_CANCELLED"] == 1) & (b["IS_DIVERTED"] == 1)).sum() == 0
        assert b["CRS_DEP_HOUR"].between(0, 23).all()

        neg_arr += int((b["ARR_DELAY_MIN"] < 0).sum())
        canc_rows += int(b["IS_CANCELLED"].sum())
        div_rows += int(b["IS_DIVERTED"].sum())

    assert total_rows == 7_079_061
    assert neg_arr == 4_318_552
    assert canc_rows == 96_315
    assert div_rows == 17_499
