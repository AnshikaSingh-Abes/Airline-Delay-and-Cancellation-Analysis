# Technical Documentation: System Architecture, Code & SQL Reference

## 1. System Architecture & Data Flow

```text
[USDOT BTS Raw ZIPs (12 x 2024)]  -->  data/raw/*.zip (337.90 MB zipped / 3.05 GB CSV)
           |
           v  (src/eda_profiling.py - 250k row chunks)
[EDA Profile & Charts]             -->  reports/eda_profile_2024.json + reports/figures/eda_*.png
           |
           v  (src/data_cleaning.py + src/data_validation.py - 300k row chunks)
[Cleaned Star Schema (Silver)]     -->  data/processed/dim_*.csv + fact_flights.parquet (191.28 MB)
           |
           +---> [Oracle Warehouse Loader] (src/database_loader.py -> sql/01..06_*.sql)
           +---> [KPI & Benchmark Engine]  (src/kpi_analysis.py -> reports/kpi_results_2024.json)
           +---> [Automated Quality Tests] (tests/test_data_quality.py + test_kpi_validation.py)
           +---> [Power BI Analytics]      (powerbi/dax_measures.md + dashboard_design_guide.md)
```

---

## 2. Database Schema & Table Descriptions

- **`FACT_FLIGHTS` (`7,079,061` rows, `45` columns):** Grain = 1 scheduled flight leg. Stores surrogate primary key (`FLIGHT_KEY`), 5 foreign keys (`DATE_KEY`, `AIRLINE_KEY`, `ORIGIN_AIRPORT_KEY`, `DEST_AIRPORT_KEY`, `ROUTE_KEY`), schedule/actual HHMM clocks, departure/arrival delay minutes (preserving negatives), operational status (`Completed`, `Cancelled`, `Diverted`), delay severity tier, edge-case flags (`IS_OVERNIGHT_SCHED`, `IS_OVERNIGHT_ACTUAL`, `HAS_2400_CLOCK`, `IS_EXTREME_DELAY`, `IS_VALID_SCHEDULE_FLAG`), and BTS delay cause breakdown (`CARRIER_DELAY_MIN`..`LATE_AIRCRAFT_DELAY_MIN`).
- **`DIM_DATE` (`366` rows):** Surrogate `DATE_KEY` (`YYYYMMDD`), calendar `FLIGHT_DATE`, year (`2024`), quarter (`1–4`), month (`1–12`), month names, day of week (`1–7`), day name, and `IS_WEEKEND`.
- **`DIM_AIRLINE` (`15` rows):** Surrogate `AIRLINE_KEY`, `AIRLINE_CODE`, `DOT_AIRLINE_ID`, `IATA_CODE`, verified 2024 `AIRLINE_NAME`, and `CARRIER_GROUP` (`Mainline`, `Regional`, `ULCC`).
- **`DIM_AIRPORT` (`348` rows):** Role-playing airport dimension supporting both `ORIGIN_AIRPORT_KEY` and `DEST_AIRPORT_KEY` via `AIRPORT_KEY`, `AIRPORT_CODE`, `DOT_AIRPORT_ID`, `CITY_NAME`, `CITY_SHORT`, `STATE_CODE`, `STATE_NAME`, and `WAC_CODE`.
- **`DIM_ROUTE` (`6,805` rows):** Surrogate `ROUTE_KEY`, `ROUTE_CODE` (`ORIGIN-DEST`), `ORIGIN_AIRPORT_KEY`, `DEST_AIRPORT_KEY`, `ORIGIN_CODE`, `DEST_CODE`, `DISTANCE_MILES`, and `DISTANCE_GROUP`.

---

## 3. Python Module & Function Reference

| Module | Key Functions | Responsibility |
|---|---|---|
| `src/acquire_data.py` | `download_file()`, `inspect_zip_csv()`, `acquire_year()` | Downloads 12 monthly BTS 2024 ZIPs (TranStats primary + S3 verbatim fallback), verifies 44 required columns, writes `acquisition_metadata.json`. |
| `src/eda_profiling.py` | `RunningStats`, `is_valid_hhmm_series()`, `run_profiling()` | Streams 7.08M rows in 250k chunks; computes exact percentiles, null rates, duplicate hashes, cardinality, and all 8 edge cases. |
| `src/eda_charts.py` | `generate_eda_charts()` | Renders 5 publication-grade EDA charts from `eda_profile_2024.json` into `reports/figures/`. |
| `src/data_validation.py` | `format_hhmm_series()`, `extract_dep_hour()`, `classify_flight_status()`, `classify_delay_severity()`, `validate_chunk_invariants()` | Enforces time formatting (`2400` safe), status & severity classification, and per-chunk invariant assertions. |
| `src/data_cleaning.py` | `build_dimensions()`, `clean_chunk()`, `run_cleaning_pipeline()` | Two-pass chunked cleaner exporting `dim_*.csv`, `fact_flights.parquet`, and `cleaning_metrics.json`. |
| `src/generate_diagrams.py` | `build_star_schema_diagram()`, `build_er_diagram()` | Programmatically generates `docs/star_schema.png` and `docs/er_diagram.png`. |
| `src/database_loader.py` | `load_dimensions()`, `load_fact_flights()` | `python-oracledb` thin-mode transactional loader using env vars (`ORACLE_USER`, `ORACLE_PASSWORD`, `ORACLE_DSN`), supporting `--dry-run`. |
| `src/kpi_analysis.py` | `_agg_kpis()`, `run_kpi_analysis()` | Columnar Parquet KPI engine computing all 18 analytical aggregations and 3 KPI charts. |

---

## 4. Oracle SQL Script Reference

1. `sql/01_create_tables.sql`: Idempotent drop block + Oracle DDL creating all 5 tables (`NUMBER`, `VARCHAR2`, `DATE`, `TIMESTAMP`).
2. `sql/02_create_constraints.sql`: Primary keys, unique constraints, 7 foreign keys (including role-playing Origin/Dest FKs), 13 `CHECK` constraints, and 7 analytical B-tree indexes.
3. `sql/03_load_data.sql`: `MERGE INTO` dimension upsert template, `DBMS_STATS.GATHER_TABLE_STATS` refresh block, and `src/database_loader.py` execution guide.
4. `sql/04_data_quality_checks.sql`: Post-load row reconciliation, orphan FK audit, cancelled/diverted `ARR_DELAY_MIN IS NULL` audit, negative delay check, and duplicate key audit.
5. `sql/05_business_analysis_queries.sql`: All 18 analytical queries using `CTE`s, `GROUP BY`, `HAVING`, `CASE`, `NULLIF`, `RANK() OVER`, `LAG() OVER`, and `FETCH FIRST N ROWS ONLY`.
6. `sql/06_create_views.sql`: 5 reusable BI views (`VW_AIRLINE_PERFORMANCE`, `VW_MONTHLY_OPERATIONAL_TRENDS`, `VW_AIRPORT_PERFORMANCE`, `VW_ROUTE_PERFORMANCE`, `VW_DIM_DEST_AIRPORT`).

---

## 5. DAX Measure & Data Validation Rules Summary

- **Denominator Hygiene:** `[Cancellation Rate (%)]` keeps cancelled flights in `[Total Scheduled Flights]`; `[On-Time Rate (%)]` uses `[Completed With Valid Arrival Delay]` (while `ontime_rate_scheduled_denom_pct` in Python mirrors DOT ATCR for external reconciliation).
- **Negative Delay Preservation:** `[Avg Arrival Delay (min)]` averages `ARR_DELAY_MIN` across `FLIGHT_STATUS = "Completed"` without clamping negatives; `[Avg Arrival Delay - Delayed Flights Only (min)]` filters strictly `ARR_DELAY_MIN >= 15` so the two are never conflated.
- **Role-Playing Airports:** Destination airport measures use `USERELATIONSHIP(FACT_FLIGHTS[DEST_AIRPORT_KEY], DIM_AIRPORT[AIRPORT_KEY])` so one `DIM_AIRPORT` table serves both origin and destination slicing.

---

## 6. End-to-End Execution Workflow

```bash
# 1. Acquire raw 2024 BTS monthly archives (skip if data/raw/*.zip already present)
python src/acquire_data.py --year 2024

# 2. Run Phase 2 chunked EDA & generate EDA charts
python src/eda_profiling.py
python src/eda_charts.py

# 3. Run Phase 3 chunked cleaning & Star Schema Parquet export
python src/data_cleaning.py

# 4. Generate ER & Star Schema diagrams
python src/generate_diagrams.py

# 5. Compute Phase 7 KPI results & charts
python src/kpi_analysis.py

# 6. Validate Oracle loader payload (dry-run; omit --dry-run when ORACLE_* env vars are set)
python src/database_loader.py --dry-run

# 7. Run automated data quality & KPI reconciliation tests
pytest -v tests/
```
