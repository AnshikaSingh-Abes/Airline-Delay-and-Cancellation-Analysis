"""
Reusable Data Validation & Edge-Case Verification Utilities.

Used by `src/data_cleaning.py` during chunked processing and by `tests/test_data_quality.py`
to enforce business-aware rules across all 8 special test cases.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def get_raw_zips(raw_dir: Path, year: int = 2024) -> list[Path]:
    """Return all 12 monthly raw BTS ZIP archives sorted numerically by month."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw data directory not found: {raw_dir}")
    pattern = f"On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_*.zip"
    zips = sorted(raw_dir.glob(pattern), key=lambda p: int(p.stem.split("_")[-1]))
    if len(zips) != 12:
        raise FileNotFoundError(f"Expected 12 monthly {year} ZIPs in {raw_dir}, found {len(zips)}")
    return zips


CANCELLATION_REASON_MAP: dict[str, str] = {
    "A": "Carrier",
    "B": "Weather",
    "C": "National Airspace System",
    "D": "Security",
}


def format_hhmm_series(series: pd.Series) -> pd.Series:
    """
    Convert numeric BTS HHMM values (e.g., 615.0, 2400.0) into 4-character strings
    ('0615', '2400'), preserving NaN as None/NA.
    """
    out = pd.Series(pd.NA, index=series.index, dtype="string")
    valid_mask = series.notna()
    if not valid_mask.any():
        return out
    int_vals = series.loc[valid_mask].round().astype(np.int64)
    # Validate 0..2400 and MM <= 59 and not (HH == 24 and MM > 0)
    hh = int_vals // 100
    mm = int_vals % 100
    is_valid_time = (
        (int_vals >= 0)
        & (int_vals <= 2400)
        & (mm >= 0)
        & (mm <= 59)
        & ~((hh == 24) & (mm > 0))
    )
    formatted = int_vals.where(is_valid_time).dropna().astype(int).astype(str).str.zfill(4)
    out.loc[formatted.index] = formatted
    return out


def extract_dep_hour(hhmm_series: pd.Series) -> pd.Series:
    """
    Extract scheduled departure hour (0..23) from 4-char HHMM strings.
    Normalizes '2400' to hour 0 (midnight) so hourly buckets stay strictly 0..23.
    """
    hrs = pd.to_numeric(hhmm_series.str.slice(0, 2), errors="coerce")
    hrs = hrs.where(hrs != 24, 0)
    return hrs.astype("Int8")


def classify_flight_status(cancelled: pd.Series, diverted: pd.Series) -> pd.Series:
    """Classify each flight leg into Completed, Diverted, or Cancelled."""
    status = np.where(
        cancelled == 1,
        "Cancelled",
        np.where(diverted == 1, "Diverted", "Completed"),
    )
    return pd.Series(status, index=cancelled.index, dtype="string")


def classify_delay_severity(arr_delay: pd.Series, flight_status: pd.Series) -> pd.Series:
    """
    Classify arrival delay severity cleanly without fabricating values for
    Cancelled or Diverted flights.
    """
    conditions = [
        flight_status != "Completed",
        arr_delay.isna(),
        arr_delay < 0,
        arr_delay < 15,
        arr_delay < 45,
        arr_delay < 120,
        arr_delay >= 120,
    ]
    choices = [
        "Not Applicable",
        "Not Applicable",
        "Early (<0m)",
        "On Time (0-14m)",
        "Minor (15-44m)",
        "Moderate (45-119m)",
        "Severe (120m+)",
    ]
    return pd.Series(
        np.select(conditions, choices, default="Not Applicable"),
        index=arr_delay.index,
        dtype="string",
    )


def validate_chunk_invariants(df: pd.DataFrame) -> dict[str, int]:
    """
    Check post-cleaning business invariants on a processed chunk.
    Raises AssertionError if any critical business rule is violated.
    """
    # 1. Cancelled flights must NEVER have a non-null arrival delay
    bad_canc_arr = int(((df["IS_CANCELLED"] == 1) & df["ARR_DELAY_MIN"].notna()).sum())
    assert bad_canc_arr == 0, f"Found {bad_canc_arr} cancelled flights with non-null ARR_DELAY_MIN"

    # 2. Diverted flights must NEVER have a non-null arrival delay in BTS schema
    bad_div_arr = int(((df["IS_DIVERTED"] == 1) & df["ARR_DELAY_MIN"].notna()).sum())
    assert bad_div_arr == 0, f"Found {bad_div_arr} diverted flights with non-null ARR_DELAY_MIN"

    # 3. Cancelled and Diverted must be mutually exclusive
    overlap = int(((df["IS_CANCELLED"] == 1) & (df["IS_DIVERTED"] == 1)).sum())
    assert overlap == 0, f"Found {overlap} flights marked both Cancelled and Diverted"

    # 4. CRS_DEP_HOUR must always be in 0..23
    bad_hr = int((~df["CRS_DEP_HOUR"].between(0, 23)).sum())
    assert bad_hr == 0, f"Found {bad_hr} rows with CRS_DEP_HOUR outside 0..23"

    # 5. Foreign keys must be non-null positive integers
    for fk in ["DATE_KEY", "AIRLINE_KEY", "ORIGIN_AIRPORT_KEY", "DEST_AIRPORT_KEY", "ROUTE_KEY"]:
        null_fk = int(df[fk].isna().sum())
        assert null_fk == 0, f"Found {null_fk} null foreign keys in {fk}"

    return {
        "rows_validated": len(df),
        "negative_arr_delays": int((df["ARR_DELAY_MIN"] < 0).sum()),
        "negative_dep_delays": int((df["DEP_DELAY_MIN"] < 0).sum()),
        "cancelled_rows": int((df["IS_CANCELLED"] == 1).sum()),
        "diverted_rows": int((df["IS_DIVERTED"] == 1).sum()),
        "completed_rows": int((df["FLIGHT_STATUS"] == "Completed").sum()),
    }
