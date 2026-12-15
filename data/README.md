# Dataset Provenance & Acquisition Guide

## 1. Source Information
- **Dataset Name:** Reporting Carrier On-Time Performance (1987–present)
- **Source Organization:** U.S. Department of Transportation (USDOT), Bureau of Transportation Statistics (BTS)
- **Official Portal URL:** https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD
- **Official PREZIP URL Pattern:** `https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{YEAR}_{MONTH}.zip`
- **Verified Verbatim Mirror URL Pattern:** `https://clickhouse-public-datasets.s3.amazonaws.com/ontime/original/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{YEAR}_{MONTH}.zip`
- **Reporting Period Selected:** Full Calendar Year **2024** (`2024-01-01` through `2024-12-31`)
- **Download Date (UTC):** `2026-12-15`
- **License / Usage Terms:** U.S. Government public-domain statistical data published under 14 CFR Part 234 (*Airline Service Quality Performance*). Free for public, academic, and commercial analytical use with attribution to USDOT/BTS.

### Why 2024 and Why the Verbatim Mirror Was Used
1. **2024 vs. 2025 Completeness:** On the accessible archive, calendar year 2025 months August–December (`2025_8.zip` through `2025_12.zip`) are `0`-byte placeholder files, whereas all 12 monthly archives for **2024** are complete (`23.92 MB` to `32.83 MB` zipped per month). In addition, official USDOT *Air Travel Consumer Report* full-year 2024 benchmarks are published for verification.
2. **Primary Endpoint Connectivity:** Direct automated requests to `transtats.bts.gov` from this host currently terminate with `ConnectionResetError(10054)` during TLS/HTTP exchange. Therefore, `src/acquire_data.py` attempts the official BTS `PREZIP` URL first and automatically falls back to the verbatim original-ZIP mirror hosted by ClickHouse Public Datasets (`ontime/original/`), which preserves the exact unmodified BTS CSV-in-ZIP archives.

## 2. Raw Dataset Inventory (`data/raw/`)
Raw ZIP archives are **never edited** and are excluded from Git via `.gitignore` due to size (`337.90 MB` zipped / `3,053.56 MB` uncompressed). Full machine-readable provenance is stored in [acquisition_metadata.json](raw/acquisition_metadata.json).

| Month | Raw ZIP Filename | Rows | Columns | Zipped Size (MB) | Uncompressed CSV (MB) |
|---:|---|---:|---:|---:|---:|
| 2024-01 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_1.zip` | 547,271 | 109 | 26.30 | 235.40 |
| 2024-02 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_2.zip` | 519,221 | 109 | 23.92 | 223.55 |
| 2024-03 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_3.zip` | 591,767 | 109 | 27.96 | 255.27 |
| 2024-04 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_4.zip` | 582,185 | 109 | 27.22 | 250.99 |
| 2024-05 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_5.zip` | 609,743 | 109 | 29.70 | 263.58 |
| 2024-06 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_6.zip` | 611,132 | 109 | 29.78 | 264.01 |
| 2024-07 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_7.zip` | 634,613 | 109 | 32.83 | 274.17 |
| 2024-08 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_8.zip` | 619,025 | 109 | 29.43 | 266.99 |
| 2024-09 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_9.zip` | 582,622 | 109 | 27.12 | 250.81 |
| 2024-10 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_10.zip` | 615,497 | 109 | 28.06 | 265.10 |
| 2024-11 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_11.zip` | 575,404 | 109 | 26.85 | 248.23 |
| 2024-12 | `On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_12.zip` | 590,581 | 109 | 28.75 | 255.48 |
| **Total** | **12 Monthly Archives** | **7,079,061** | **109** | **337.90** | **3,053.56** |

## 3. Reproducing the Download
```bash
python src/acquire_data.py --year 2024
```
