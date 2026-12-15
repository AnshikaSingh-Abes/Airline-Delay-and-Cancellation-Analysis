"""
Phase 2: Memory-Efficient Chunked EDA & Data Profiling Script.

Streams all 12 monthly BTS 2024 ZIP archives (~7.08M rows) in chunks without
modifying any raw files, computing genuine summary statistics, missingness,
duplicate counts, cardinality, numerical quantiles, and all 8 special test cases.

Outputs:
    reports/eda_profile_2024.json
"""

from __future__ import annotations

import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_validation import get_raw_zips

RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "reports"
PROFILE_JSON_PATH = REPORTS_DIR / "eda_profile_2024.json"

CORE_COLS = [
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
    "OriginAirportSeqID",
    "OriginCityMarketID",
    "Origin",
    "OriginCityName",
    "OriginState",
    "OriginStateFips",
    "OriginStateName",
    "OriginWac",
    "DestAirportID",
    "DestAirportSeqID",
    "DestCityMarketID",
    "Dest",
    "DestCityName",
    "DestState",
    "DestStateFips",
    "DestStateName",
    "DestWac",
    "CRSDepTime",
    "DepTime",
    "DepDelay",
    "DepDelayMinutes",
    "DepDel15",
    "DepTimeBlk",
    "TaxiOut",
    "WheelsOff",
    "WheelsOn",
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
    "Flights",
    "Distance",
    "DistanceGroup",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay",
    "DivAirportLandings",
    "DivReachedDest",
    "DivActualElapsedTime",
    "DivArrDelay",
    "DivDistance",
]

NUMERIC_DIST_COLS = [
    "DepDelay",
    "ArrDelay",
    "CRSElapsedTime",
    "ActualElapsedTime",
    "AirTime",
    "Distance",
    "TaxiOut",
    "TaxiIn",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay",
]

TIME_COLS = ["CRSDepTime", "DepTime", "CRSArrTime", "ArrTime"]

NATURAL_KEY_COLS = [
    "FlightDate",
    "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Origin",
    "Dest",
    "CRSDepTime",
]


class RunningStats:
    """Streaming mean, variance (Welford), min, max, and exact Counter."""

    def __init__(self) -> None:
        self.count = 0
        self.null_count = 0
        self.mean = 0.0
        self.m2 = 0.0
        self.min_val = math.inf
        self.max_val = -math.inf
        self.freq: Counter[float] = Counter()

    def update(self, series: pd.Series) -> None:
        self.null_count += int(series.isna().sum())
        valid = series.dropna().to_numpy(dtype=np.float64)
        n = len(valid)
        if n == 0:
            return
        # Batch Welford update
        batch_mean = float(valid.mean())
        batch_var = float(valid.var(ddof=0))
        batch_m2 = batch_var * n
        delta = batch_mean - self.mean
        new_count = self.count + n
        self.mean = self.mean + delta * (n / new_count)
        self.m2 = self.m2 + batch_m2 + (delta ** 2) * (self.count * n / new_count)
        self.count = new_count
        bmin = float(valid.min())
        bmax = float(valid.max())
        if bmin < self.min_val:
            self.min_val = bmin
        if bmax > self.max_val:
            self.max_val = bmax
        # Exact counts for rounded values (BTS delays/times are integer minutes)
        vals, counts = np.unique(valid, return_counts=True)
        for v, c in zip(vals, counts):
            self.freq[float(v)] += int(c)

    def quantiles(self, qs: list[float]) -> dict[str, float | None]:
        if self.count == 0:
            return {f"p{q}": None for q in qs}
        sorted_items = sorted(self.freq.items(), key=lambda x: x[0])
        out = {}
        for q in qs:
            target = (q / 100.0) * (self.count - 1)
            lo_idx = int(math.floor(target))
            hi_idx = int(math.ceil(target))
            cum = 0
            lo_val = None
            hi_val = None
            for val, cnt in sorted_items:
                prev_cum = cum
                cum += cnt
                if lo_val is None and cum > lo_idx:
                    lo_val = val
                if hi_val is None and cum > hi_idx:
                    hi_val = val
                if lo_val is not None and hi_val is not None:
                    break
            frac = target - lo_idx
            out[f"p{q}"] = round(lo_val + frac * (hi_val - lo_val), 4)
        return out

    def to_dict(self) -> dict:
        if self.count == 0:
            return {"count": 0, "null_count": self.null_count}
        std = math.sqrt(self.m2 / (self.count - 1)) if self.count > 1 else 0.0
        q = self.quantiles([1, 5, 25, 50, 75, 95, 99, 99.9])
        return {
            "count": self.count,
            "null_count": self.null_count,
            "min": self.min_val,
            "max": self.max_val,
            "mean": round(self.mean, 4),
            "std": round(std, 4),
            "quantiles": q,
        }


def is_valid_hhmm_series(s: pd.Series) -> pd.Series:
    """Return boolean mask of non-null values that are valid BTS HHMM (0..2400, MM<60)."""
    vals = s.dropna()
    int_vals = vals.astype(np.int64)
    hh = int_vals // 100
    mm = int_vals % 100
    valid = (
        (int_vals >= 0)
        & (int_vals <= 2400)
        & (mm >= 0)
        & (mm <= 59)
        & ~((hh == 24) & (mm > 0))
    )
    return valid


def run_profiling(chunk_size: int = 250_000) -> dict:
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}")
    zip_files = get_raw_zips(RAW_DIR, year=2024)

    total_rows = 0
    all_columns: list[str] = []
    null_counts: Counter[str] = Counter()
    raw_dtypes_sample: dict[str, str] = {}

    # Exact row hash & natural key hash tracking
    seen_full_hashes: set[int] = set()
    exact_dup_count = 0
    seen_nk_hashes: set[int] = set()
    nk_dup_count = 0
    nk_dup_samples: list[dict] = []

    # Cardinality sets / mappings
    airlines_set: set[tuple] = set()
    origin_airports: set[tuple] = set()
    dest_airports: set[tuple] = set()
    airport_code_to_names: defaultdict[str, set[str]] = defaultdict(set)
    airport_code_to_ids: defaultdict[str, set[int]] = defaultdict(set)
    routes_set: set[tuple[str, str]] = set()
    route_distances: defaultdict[tuple[str, str], set[float]] = defaultdict(set)
    flight_dates: set[str] = set()
    invalid_dates_count = 0

    # Numerical distributions
    num_stats = {col: RunningStats() for col in NUMERIC_DIST_COLS}

    # Edge cases & operational aggregations
    edge_cases = {
        "cancelled_total": 0,
        "cancelled_with_dep_time": 0,
        "cancelled_with_arr_time": 0,
        "cancelled_with_dep_delay": 0,
        "cancelled_with_arr_delay": 0,
        "cancelled_missing_dep_and_arr_time": 0,
        "cancellation_codes": Counter(),
        "diverted_total": 0,
        "diverted_and_cancelled": 0,
        "diverted_reached_dest": Counter(),
        "diverted_landings": Counter(),
        "diverted_missing_arr_time": 0,
        "diverted_missing_arr_delay": 0,
        "operated_total": 0,
        "operated_missing_dep_time": 0,
        "operated_missing_arr_time": 0,
        "operated_missing_dep_delay": 0,
        "operated_missing_arr_delay": 0,
        "missing_crs_dep_time": 0,
        "missing_crs_arr_time": 0,
        "negative_dep_delay_operated": 0,
        "negative_arr_delay_operated": 0,
        "time_2400_counts": Counter(),
        "time_0000_counts": Counter(),
        "invalid_time_counts": Counter(),
        "overnight_scheduled_count": 0,
        "overnight_actual_operated_count": 0,
        "extreme_dep_delay_180": 0,
        "extreme_dep_delay_360": 0,
        "extreme_dep_delay_720": 0,
        "extreme_dep_delay_1440": 0,
        "extreme_arr_delay_180": 0,
        "extreme_arr_delay_360": 0,
        "extreme_arr_delay_720": 0,
        "extreme_arr_delay_1440": 0,
        "nonpositive_distance": 0,
        "nonpositive_air_time": 0,
        "nonpositive_actual_elapsed": 0,
        "nonpositive_crs_elapsed": 0,
    }
    top_extreme_arr_delays: list[dict] = []

    # Aggregations for EDA charts
    monthly_agg: dict[int, dict] = defaultdict(
        lambda: {"scheduled": 0, "cancelled": 0, "diverted": 0, "operated": 0,
                 "arr_delay_sum": 0.0, "arr_delay_cnt": 0,
                 "dep_delay_sum": 0.0, "dep_delay_cnt": 0,
                 "ontime_arr_cnt": 0}
    )
    airline_agg: dict[str, dict] = defaultdict(
        lambda: {"scheduled": 0, "cancelled": 0, "diverted": 0, "operated": 0,
                 "arr_delay_sum": 0.0, "arr_delay_cnt": 0,
                 "dep_delay_sum": 0.0, "dep_delay_cnt": 0,
                 "ontime_arr_cnt": 0}
    )
    dow_agg: dict[int, dict] = defaultdict(
        lambda: {"scheduled": 0, "cancelled": 0, "arr_delay_sum": 0.0, "arr_delay_cnt": 0, "ontime_arr_cnt": 0}
    )
    hour_agg: dict[int, dict] = defaultdict(
        lambda: {"scheduled": 0, "cancelled": 0, "arr_delay_sum": 0.0, "arr_delay_cnt": 0, "dep_delay_sum": 0.0, "dep_delay_cnt": 0}
    )

    for zp in zip_files:
        month_num = int(zp.stem.split("_")[-1])
        with zipfile.ZipFile(zp, "r") as zf:
            csv_name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
            # First inspect all 109 columns on chunk 0 of month 1
            if not all_columns:
                with zf.open(csv_name) as f0:
                    sample_df = pd.read_csv(f0, nrows=1000, low_memory=False)
                all_columns = [c for c in sample_df.columns if not str(c).startswith("Unnamed:")]
                raw_dtypes_sample = {c: str(sample_df[c].dtype) for c in all_columns}

            with zf.open(csv_name) as f_stream:
                reader = pd.read_csv(
                    f_stream,
                    usecols=lambda c: c in all_columns,
                    chunksize=chunk_size,
                    low_memory=False,
                )
                for chunk in reader:
                    n = len(chunk)
                    total_rows += n

                    # 1. Null counts across ALL 109 columns
                    chunk_nulls = chunk.isna().sum()
                    for col, cnt in chunk_nulls.items():
                        if cnt:
                            null_counts[col] += int(cnt)

                    # 2. Exact full-row duplicate check (64-bit hash across all 109 cols)
                    row_hashes = pd.util.hash_pandas_object(chunk, index=False).to_numpy()
                    for h in row_hashes:
                        hi = int(h)
                        if hi in seen_full_hashes:
                            exact_dup_count += 1
                        else:
                            seen_full_hashes.add(hi)

                    # 3. Natural flight key duplicate check
                    nk_hashes = pd.util.hash_pandas_object(chunk[NATURAL_KEY_COLS], index=False).to_numpy()
                    for idx_i, h in enumerate(nk_hashes):
                        hi = int(h)
                        if hi in seen_nk_hashes:
                            nk_dup_count += 1
                            if len(nk_dup_samples) < 10:
                                row = chunk.iloc[idx_i]
                                nk_dup_samples.append({
                                    "FlightDate": str(row["FlightDate"]),
                                    "Reporting_Airline": str(row["Reporting_Airline"]),
                                    "Flight_Number": int(row["Flight_Number_Reporting_Airline"]) if pd.notna(row["Flight_Number_Reporting_Airline"]) else None,
                                    "Origin": str(row["Origin"]),
                                    "Dest": str(row["Dest"]),
                                    "CRSDepTime": int(row["CRSDepTime"]) if pd.notna(row["CRSDepTime"]) else None,
                                    "Cancelled": int(row["Cancelled"]),
                                })
                        else:
                            seen_nk_hashes.add(hi)

                    # 4. Cardinality & Star Schema support checks
                    for tup in chunk[["Reporting_Airline", "DOT_ID_Reporting_Airline", "IATA_CODE_Reporting_Airline"]].drop_duplicates().itertuples(index=False, name=None):
                        airlines_set.add(tup)

                    for tup in chunk[["OriginAirportID", "Origin", "OriginCityName", "OriginState", "OriginStateName", "OriginWac"]].drop_duplicates().itertuples(index=False, name=None):
                        origin_airports.add(tup)
                        airport_code_to_ids[str(tup[1])].add(int(tup[0]))
                        airport_code_to_names[str(tup[1])].add(f"{tup[2]}, {tup[3]}")

                    for tup in chunk[["DestAirportID", "Dest", "DestCityName", "DestState", "DestStateName", "DestWac"]].drop_duplicates().itertuples(index=False, name=None):
                        dest_airports.add(tup)
                        airport_code_to_ids[str(tup[1])].add(int(tup[0]))
                        airport_code_to_names[str(tup[1])].add(f"{tup[2]}, {tup[3]}")

                    for o, d, dist in chunk[["Origin", "Dest", "Distance"]].drop_duplicates().itertuples(index=False, name=None):
                        routes_set.add((str(o), str(d)))
                        if pd.notna(dist):
                            route_distances[(str(o), str(d))].add(float(dist))

                    parsed_dates = pd.to_datetime(chunk["FlightDate"], format="%Y-%m-%d", errors="coerce")
                    bad_dt = parsed_dates.isna() | (parsed_dates.dt.year != 2024)
                    invalid_dates_count += int(bad_dt.sum())
                    flight_dates.update(chunk["FlightDate"].dropna().astype(str).unique())

                    # 5. Numerical distributions
                    for col in NUMERIC_DIST_COLS:
                        num_stats[col].update(chunk[col])

                    # 6. Special Edge Cases
                    canc_mask = chunk["Cancelled"] == 1
                    div_mask = chunk["Diverted"] == 1
                    op_mask = ~canc_mask

                    edge_cases["cancelled_total"] += int(canc_mask.sum())
                    edge_cases["diverted_total"] += int(div_mask.sum())
                    edge_cases["diverted_and_cancelled"] += int((canc_mask & div_mask).sum())
                    edge_cases["operated_total"] += int(op_mask.sum())

                    if canc_mask.any():
                        cdf = chunk.loc[canc_mask]
                        edge_cases["cancelled_with_dep_time"] += int(cdf["DepTime"].notna().sum())
                        edge_cases["cancelled_with_arr_time"] += int(cdf["ArrTime"].notna().sum())
                        edge_cases["cancelled_with_dep_delay"] += int(cdf["DepDelay"].notna().sum())
                        edge_cases["cancelled_with_arr_delay"] += int(cdf["ArrDelay"].notna().sum())
                        edge_cases["cancelled_missing_dep_and_arr_time"] += int((cdf["DepTime"].isna() & cdf["ArrTime"].isna()).sum())
                        cc_counts = cdf["CancellationCode"].fillna("MISSING").astype(str).value_counts()
                        for k, v in cc_counts.items():
                            edge_cases["cancellation_codes"][k] += int(v)

                    if div_mask.any():
                        ddf = chunk.loc[div_mask]
                        edge_cases["diverted_missing_arr_time"] += int(ddf["ArrTime"].isna().sum())
                        edge_cases["diverted_missing_arr_delay"] += int(ddf["ArrDelay"].isna().sum())
                        for k, v in ddf["DivReachedDest"].fillna(-1).astype(int).value_counts().items():
                            edge_cases["diverted_reached_dest"][str(k)] += int(v)
                        for k, v in ddf["DivAirportLandings"].fillna(-1).astype(int).value_counts().items():
                            edge_cases["diverted_landings"][str(k)] += int(v)

                    op_df = chunk.loc[op_mask]
                    edge_cases["operated_missing_dep_time"] += int(op_df["DepTime"].isna().sum())
                    edge_cases["operated_missing_arr_time"] += int(op_df["ArrTime"].isna().sum())
                    edge_cases["operated_missing_dep_delay"] += int(op_df["DepDelay"].isna().sum())
                    edge_cases["operated_missing_arr_delay"] += int(op_df["ArrDelay"].isna().sum())
                    edge_cases["missing_crs_dep_time"] += int(chunk["CRSDepTime"].isna().sum())
                    edge_cases["missing_crs_arr_time"] += int(chunk["CRSArrTime"].isna().sum())

                    edge_cases["negative_dep_delay_operated"] += int((op_df["DepDelay"] < 0).sum())
                    edge_cases["negative_arr_delay_operated"] += int((op_df["ArrDelay"] < 0).sum())

                    for tcol in TIME_COLS:
                        nonnull_t = chunk[tcol].dropna()
                        edge_cases["time_2400_counts"][tcol] += int((nonnull_t == 2400).sum())
                        edge_cases["time_0000_counts"][tcol] += int((nonnull_t == 0).sum())
                        valid_t = is_valid_hhmm_series(nonnull_t)
                        edge_cases["invalid_time_counts"][tcol] += int((~valid_t).sum())

                    both_crs = chunk["CRSDepTime"].notna() & chunk["CRSArrTime"].notna()
                    edge_cases["overnight_scheduled_count"] += int(
                        (chunk.loc[both_crs, "CRSArrTime"] < chunk.loc[both_crs, "CRSDepTime"]).sum()
                    )
                    both_act = op_df["DepTime"].notna() & op_df["ArrTime"].notna()
                    edge_cases["overnight_actual_operated_count"] += int(
                        (op_df.loc[both_act, "ArrTime"] < op_df.loc[both_act, "DepTime"]).sum()
                    )

                    # Extreme delays
                    for thresh, key in [(180, "180"), (360, "360"), (720, "720"), (1440, "1440")]:
                        edge_cases[f"extreme_dep_delay_{key}"] += int((op_df["DepDelay"] >= thresh).sum())
                        edge_cases[f"extreme_arr_delay_{key}"] += int((op_df["ArrDelay"] >= thresh).sum())

                    ext_df = op_df[op_df["ArrDelay"] >= 1440]
                    if not ext_df.empty:
                        for _, r in ext_df.nlargest(5, "ArrDelay").iterrows():
                            top_extreme_arr_delays.append({
                                "FlightDate": str(r["FlightDate"]),
                                "Reporting_Airline": str(r["Reporting_Airline"]),
                                "Flight_Number": int(r["Flight_Number_Reporting_Airline"]) if pd.notna(r["Flight_Number_Reporting_Airline"]) else None,
                                "Origin": str(r["Origin"]),
                                "Dest": str(r["Dest"]),
                                "DepDelay": float(r["DepDelay"]) if pd.notna(r["DepDelay"]) else None,
                                "ArrDelay": float(r["ArrDelay"]),
                            })
                        top_extreme_arr_delays = sorted(
                            top_extreme_arr_delays, key=lambda x: x["ArrDelay"], reverse=True
                        )[:10]

                    # Impossible numeric checks
                    edge_cases["nonpositive_distance"] += int((chunk["Distance"] <= 0).sum())
                    edge_cases["nonpositive_air_time"] += int((chunk["AirTime"] <= 0).sum())
                    edge_cases["nonpositive_actual_elapsed"] += int((chunk["ActualElapsedTime"] <= 0).sum())
                    edge_cases["nonpositive_crs_elapsed"] += int((chunk["CRSElapsedTime"] <= 0).sum())

                    # 7. Aggregations for EDA charts
                    # Monthly
                    m_rec = monthly_agg[month_num]
                    m_rec["scheduled"] += n
                    m_rec["cancelled"] += int(canc_mask.sum())
                    m_rec["diverted"] += int(div_mask.sum())
                    m_rec["operated"] += int(op_mask.sum())
                    valid_arr = op_df["ArrDelay"].dropna()
                    valid_dep = op_df["DepDelay"].dropna()
                    m_rec["arr_delay_sum"] += float(valid_arr.sum())
                    m_rec["arr_delay_cnt"] += int(len(valid_arr))
                    m_rec["dep_delay_sum"] += float(valid_dep.sum())
                    m_rec["dep_delay_cnt"] += int(len(valid_dep))
                    m_rec["ontime_arr_cnt"] += int((valid_arr < 15).sum())

                    # Airline
                    for carrier, grp in chunk.groupby("Reporting_Airline", sort=False):
                        a_rec = airline_agg[str(carrier)]
                        c_m = grp["Cancelled"] == 1
                        d_m = grp["Diverted"] == 1
                        o_grp = grp.loc[~c_m]
                        a_rec["scheduled"] += len(grp)
                        a_rec["cancelled"] += int(c_m.sum())
                        a_rec["diverted"] += int(d_m.sum())
                        a_rec["operated"] += len(o_grp)
                        va = o_grp["ArrDelay"].dropna()
                        vd = o_grp["DepDelay"].dropna()
                        a_rec["arr_delay_sum"] += float(va.sum())
                        a_rec["arr_delay_cnt"] += int(len(va))
                        a_rec["dep_delay_sum"] += float(vd.sum())
                        a_rec["dep_delay_cnt"] += int(len(vd))
                        a_rec["ontime_arr_cnt"] += int((va < 15).sum())

                    # Day of week
                    for dow, grp in chunk.groupby("DayOfWeek", sort=False):
                        d_rec = dow_agg[int(dow)]
                        c_m = grp["Cancelled"] == 1
                        o_grp = grp.loc[~c_m]
                        va = o_grp["ArrDelay"].dropna()
                        d_rec["scheduled"] += len(grp)
                        d_rec["cancelled"] += int(c_m.sum())
                        d_rec["arr_delay_sum"] += float(va.sum())
                        d_rec["arr_delay_cnt"] += int(len(va))
                        d_rec["ontime_arr_cnt"] += int((va < 15).sum())

                    # Scheduled departure hour
                    dep_hr = (chunk["CRSDepTime"].fillna(-1).astype(int) // 100) % 24
                    for hr, grp in chunk.assign(_hr=dep_hr).groupby("_hr", sort=False):
                        h_rec = hour_agg[int(hr)]
                        c_m = grp["Cancelled"] == 1
                        o_grp = grp.loc[~c_m]
                        va = o_grp["ArrDelay"].dropna()
                        vd = o_grp["DepDelay"].dropna()
                        h_rec["scheduled"] += len(grp)
                        h_rec["cancelled"] += int(c_m.sum())
                        h_rec["arr_delay_sum"] += float(va.sum())
                        h_rec["arr_delay_cnt"] += int(len(va))
                        h_rec["dep_delay_sum"] += float(vd.sum())
                        h_rec["dep_delay_cnt"] += int(len(vd))

        print(f"[Profiled] Month {month_num:02d}/2024 | cumulative rows: {total_rows:,}")

    # Post-process summaries
    null_summary = {
        col: {
            "null_count": int(null_counts[col]),
            "null_pct": round((null_counts[col] / total_rows) * 100.0, 4),
        }
        for col in all_columns
    }

    multi_id_airports = {k: sorted(list(v)) for k, v in airport_code_to_ids.items() if len(v) > 1}
    multi_name_airports = {k: sorted(list(v)) for k, v in airport_code_to_names.items() if len(v) > 1}
    varying_dist_routes = sum(1 for v in route_distances.values() if len(v) > 1)

    def finalize_agg(d: dict) -> dict:
        out = {}
        for k in sorted(d.keys()):
            v = d[k]
            row = dict(v)
            row["cancel_rate_pct"] = round(v["cancelled"] / v["scheduled"] * 100.0, 4) if v["scheduled"] else 0.0
            row["avg_arr_delay"] = round(v["arr_delay_sum"] / v["arr_delay_cnt"], 4) if v["arr_delay_cnt"] else None
            if "dep_delay_sum" in v:
                row["avg_dep_delay"] = round(v["dep_delay_sum"] / v["dep_delay_cnt"], 4) if v["dep_delay_cnt"] else None
            if "ontime_arr_cnt" in v:
                row["ontime_rate_pct"] = round(v["ontime_arr_cnt"] / v["arr_delay_cnt"] * 100.0, 4) if v["arr_delay_cnt"] else None
            out[str(k)] = row
        return out

    profile = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "total_rows": total_rows,
        "total_columns": len(all_columns),
        "columns": all_columns,
        "raw_dtypes_sample": raw_dtypes_sample,
        "null_summary": null_summary,
        "duplicates": {
            "exact_full_row_duplicates": exact_dup_count,
            "natural_key_columns": NATURAL_KEY_COLS,
            "natural_key_duplicates": nk_dup_count,
            "natural_key_duplicate_samples": nk_dup_samples,
        },
        "cardinality": {
            "unique_reporting_airlines": len(airlines_set),
            "airlines_list": sorted([list(t) for t in airlines_set]),
            "unique_origin_airport_codes": len({t[1] for t in origin_airports}),
            "unique_dest_airport_codes": len({t[1] for t in dest_airports}),
            "unique_combined_airport_codes": len(airport_code_to_ids),
            "unique_origin_airport_tuples": len(origin_airports),
            "unique_dest_airport_tuples": len(dest_airports),
            "airports_with_multiple_dot_ids": multi_id_airports,
            "airports_with_multiple_city_names": multi_name_airports,
            "unique_routes": len(routes_set),
            "routes_with_varying_distance_count": varying_dist_routes,
            "unique_flight_dates": len(flight_dates),
            "min_flight_date": min(flight_dates) if flight_dates else None,
            "max_flight_date": max(flight_dates) if flight_dates else None,
            "invalid_dates_count": invalid_dates_count,
        },
        "numerical_distributions": {col: st.to_dict() for col, st in num_stats.items()},
        "edge_cases": {
            k: dict(v) if isinstance(v, Counter) else v for k, v in edge_cases.items()
        },
        "top_extreme_arr_delays": top_extreme_arr_delays,
        "eda_aggregations": {
            "monthly": finalize_agg(monthly_agg),
            "airline": finalize_agg(airline_agg),
            "day_of_week": finalize_agg(dow_agg),
            "departure_hour": finalize_agg(hour_agg),
        },
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_JSON_PATH, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2)
    print(f"\nSaved profiling output to {PROFILE_JSON_PATH}")
    return profile


if __name__ == "__main__":
    run_profiling()
