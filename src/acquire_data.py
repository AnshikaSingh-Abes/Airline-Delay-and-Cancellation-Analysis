"""
Phase 1: Reproducible BTS On-Time Performance Dataset Acquisition Script.

Downloads the monthly Reporting Carrier On-Time Performance (1987-present)
ZIP archives for a complete calendar year from the official BTS TranStats
PREZIP endpoint, falling back to the verbatim AWS S3 public mirror
(`clickhouse-public-datasets/ontime/original/`) if TranStats resets connections.

Original raw ZIP archives are preserved untouched in `data/raw/`.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import requests

PRIMARY_BASE_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
MIRROR_BASE_URL = (
    "https://clickhouse-public-datasets.s3.amazonaws.com/ontime/original/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
METADATA_PATH = RAW_DIR / "acquisition_metadata.json"

REQUIRED_COLUMNS = [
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
    "DestAirportID",
    "Dest",
    "DestCityName",
    "DestState",
    "DestStateName",
    "CRSDepTime",
    "DepTime",
    "DepDelay",
    "DepDelayMinutes",
    "DepDel15",
    "CRSArrTime",
    "ArrTime",
    "ArrDelay",
    "ArrDelayMinutes",
    "ArrDel15",
    "Cancelled",
    "CancellationCode",
    "Diverted",
    "CRSElapsedTime",
    "ActualElapsedTime",
    "AirTime",
    "Flights",
    "Distance",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay",
]


def download_file(url: str, dest: Path, timeout: int = 30) -> bool:
    """Stream-download a file to a temporary path then atomically rename."""
    tmp_path = dest.with_suffix(".zip.part")
    try:
        with requests.get(url, stream=True, timeout=timeout) as resp:
            if resp.status_code != 200:
                return False
            with open(tmp_path, "wb") as fh:
                for chunk in resp.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        fh.write(chunk)
        tmp_path.replace(dest)
        return True
    except requests.RequestException:
        if tmp_path.exists():
            tmp_path.unlink()
        return False


def inspect_zip_csv(zip_path: Path) -> dict:
    """Inspect a raw BTS ZIP archive without modifying it on disk."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise ValueError(f"No CSV found inside {zip_path.name}")
        csv_name = csv_names[0]
        info = zf.getinfo(csv_name)
        with zf.open(csv_name, "r") as raw_bin:
            text_stream = io.TextIOWrapper(raw_bin, encoding="utf-8", errors="replace")
            reader = csv.reader(text_stream)
            header = next(reader)
            row_count = sum(1 for _ in reader)
    # BTS CSVs sometimes end each row with a trailing comma creating an empty column name
    clean_header = [col for col in header if col.strip() != ""]
    missing_required = [col for col in REQUIRED_COLUMNS if col not in clean_header]
    return {
        "zip_file": zip_path.name,
        "zip_size_bytes": zip_path.stat().st_size,
        "csv_member": csv_name,
        "csv_uncompressed_bytes": info.file_size,
        "row_count": row_count,
        "column_count": len(clean_header),
        "raw_header_count": len(header),
        "missing_required_columns": missing_required,
        "columns": clean_header,
    }


def acquire_year(year: int, months: list[int], force: bool = False) -> dict:
    """Download and verify raw monthly BTS ZIP files for the requested months."""
    if year < 1987:
        raise ValueError(f"BTS Reporting Carrier data starts in 1987, got year={year}")
    if not months or any(m < 1 or m > 12 for m in months):
        raise ValueError(f"Months must be integers in 1..12, got {months}")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for month in months:
        filename = f"On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
        dest = RAW_DIR / filename
        source_used = "existing_local"
        if force or not dest.exists() or dest.stat().st_size == 0:
            primary_url = PRIMARY_BASE_URL.format(year=year, month=month)
            mirror_url = MIRROR_BASE_URL.format(year=year, month=month)
            if download_file(primary_url, dest, timeout=15):
                source_used = primary_url
            elif download_file(mirror_url, dest, timeout=60):
                source_used = mirror_url
            else:
                raise RuntimeError(
                    f"Failed to download {filename} from both primary and mirror URLs."
                )
        stats = inspect_zip_csv(dest)
        stats["month"] = month
        stats["source_url"] = source_used
        results.append(stats)
        print(
            f"[OK] {filename}: {stats['row_count']:,} rows, "
            f"{stats['column_count']} cols, "
            f"{stats['zip_size_bytes'] / (1024 * 1024):.2f} MB zip "
            f"({stats['csv_uncompressed_bytes'] / (1024 * 1024):.2f} MB csv)"
        )

    total_rows = sum(r["row_count"] for r in results)
    total_zip_bytes = sum(r["zip_size_bytes"] for r in results)
    total_csv_bytes = sum(r["csv_uncompressed_bytes"] for r in results)

    summary = {
        "dataset_name": "Reporting Carrier On-Time Performance (1987-present)",
        "source_organization": "U.S. Department of Transportation, Bureau of Transportation Statistics (BTS)",
        "official_portal_url": "https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD",
        "official_prezip_template": PRIMARY_BASE_URL,
        "verified_mirror_template": MIRROR_BASE_URL,
        "reporting_period": f"{year}-01 to {year}-{max(months):02d}",
        "months_acquired": months,
        "download_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "license_usage_notes": (
            "U.S. Government public-domain statistical data published by USDOT/BTS "
            "(14 CFR Part 234 On-Time Reporting). Free for public, academic, and commercial analysis."
        ),
        "total_rows": total_rows,
        "column_count": results[0]["column_count"] if results else 0,
        "total_zip_size_bytes": total_zip_bytes,
        "total_csv_uncompressed_bytes": total_csv_bytes,
        "monthly_files": [
            {k: v for k, v in r.items() if k != "columns"} for r in results
        ],
        "columns_sample": results[0]["columns"] if results else [],
    }

    with open(METADATA_PATH, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print(
        f"\nSummary: {len(results)} files | {total_rows:,} total rows | "
        f"{total_zip_bytes / (1024 * 1024):.2f} MB zipped | "
        f"{total_csv_bytes / (1024 * 1024):.2f} MB uncompressed"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Acquire raw BTS flight delay ZIP files.")
    parser.add_argument("--year", type=int, default=2024, help="Calendar year to acquire")
    parser.add_argument(
        "--months",
        type=int,
        nargs="+",
        default=list(range(1, 13)),
        help="Months (1-12) to download",
    )
    parser.add_argument("--force", action="store_true", help="Re-download existing files")
    args = parser.parse_args()
    acquire_year(args.year, args.months, force=args.force)


if __name__ == "__main__":
    main()
