# Project Highlights — Technical & Analytical Achievements

A recruiter and technical reviewer summary of the strongest engineering, data-quality, warehousing, and analytical achievements in **Airline Delay and Cancellation Analysis (2024 U.S. BTS)**.

---

## 1. Engineering & Scale Highlights
- **7.08 Million-Row Chunked Python Pipeline:** Streamed `12` monthly USDOT/BTS archives (`337.90 MB` zipped / `3,053.56 MB` uncompressed CSV, `7,079,061` records, `109` usable columns) in `250k–300k` row chunks via [src/eda_profiling.py](../src/eda_profiling.py) and [src/data_cleaning.py](../src/data_cleaning.py), avoiding out-of-memory failures.
- **93.7% Storage Compression with Zero Data Loss:** Transformed `3.05 GB` of raw CSVs into a `191.28 MB` (`200,568,894` bytes) Snappy-compressed Star Schema Parquet file (`fact_flights.parquet`) plus 4 normalized dimension CSVs (`dim_date.csv`, `dim_airline.csv`, `dim_airport.csv`, `dim_route.csv`), retaining `100%` of scheduled legs (`7,079,061`).
- **Reproducible Acquisition & Carrier Name Enrichment:** [src/acquire_data.py](../src/acquire_data.py) implements primary TranStats retrieval with automatic AWS S3 verbatim fallback and logs full provenance (`acquisition_metadata.json`). [airline_lookup_2024.csv](../data/raw/airline_lookup_2024.csv) resolves legacy BTS code reuse (`MQ` = *Envoy Air*, `OH` = *PSA Airlines Inc.*).

---

## 2. Domain-Accurate Data Quality & Automated Testing
- **8 Domain Edge Cases Handled Explicitly:**
  1. **Cancelled Flights (`96,315`):** Retained for accurate cancellation-rate denominators; `ARR_DELAY_MIN` kept `NULL` (including `3,656` gate-return cancellations that had `DEP_TIME_HHMM`).
  2. **Diverted Flights (`17,499`):** Separated (`FLIGHT_STATUS = 'Diverted'`, `0` overlap with cancelled) with `ARR_DELAY_MIN = NULL`.
  3. **Negative Delays (`4,318,552` early arrivals down to `-126m`; `4,076,900` early departures down to `-96m`):** Preserved in net averages (`+7.10m`) while isolated from positive penalties (`ARR_DELAY_POS_MIN`) and delayed-only severity (`+71.58m`).
  4. **Overnight Flights & `2400` Clocks:** `238,818` scheduled and `322,041` actual overnight legs flagged; `4,488` `2400` midnight clocks preserved as `'2400'` strings and normalized to hour `0` (`0..23`).
  5. **Duplicates & Anomalies:** Cross-chunk 64-bit hashing verified `0` exact duplicates and `0` invalid dates; `3` minor source schedule anomalies (`1` null flight number, `1` null & `1` negative `CRSElapsedTime`) flagged (`IS_VALID_SCHEDULE_FLAG = 0`) without dropping rows.
  6. **Extreme Delays (`110,507` flights `>=180m`, max `+3,803m`):** Retained and tagged (`IS_EXTREME_DELAY = 1`).
- **Automated `pytest` Verification:** [tests/test_data_quality.py](../tests/test_data_quality.py) and [tests/test_kpi_validation.py](../tests/test_kpi_validation.py) verify unit edge cases, all `7.08M` Parquet FK/null invariants, EDA-vs-KPI reconciliation across `15` carriers and `12` months, USDOT benchmark parity, and Oracle SQL syntax purity.

---

## 3. Enterprise Warehousing, BI & Benchmark Reconciliation
- **Role-Playing Oracle Star Schema:** Pure Oracle DDL/constraints/indexes ([sql/01](../sql/01_create_tables.sql)–[06](../sql/06_create_views.sql)), 20+ analytical queries (`CTEs`, `RANK() OVER`, `LAG() OVER`, `FETCH FIRST`), 5 BI views, and a `python-oracledb` batch loader ([src/database_loader.py](../src/database_loader.py)) validated via `--dry-run`.
- **Single-Source-of-Truth KPIs & External DOT Reconciliation:** Python, Oracle SQL, and Power BI DAX (`USERELATIONSHIP` for role-playing destination airports) share identical formulas. On compatible scheduled-flight denominators, December 2024 on-time rates match the official USDOT *Air Travel Consumer Report* within **`0.04 pp`**: **Hawaiian (`83.56%` vs `83.6%`)**, **Southwest (`79.94%` vs `79.9%`)**, and **JetBlue (`68.34%` vs `68.3%`)**.

---

## 4. Highest-Impact Business Findings (2024)
- **Carrier Dispersion:** **Republic (`YX`, `-1.79m`, `85.93%` on-time)** and **Delta (`DL`, `+3.66m`, `82.74%` on-time, `0.91%` cancel)** led reliability; **American (`AA`, `+15.31m`, `73.87%` on-time)** and **Frontier (`F9`, `+15.25m`, `71.26%` on-time, `2.32%` cancel)** lagged.
- **Route & Hub Bottlenecks:** Top 5 worst routes (`>=300` completed) averaged `+41.2m` to `+56.3m` delay (`JAC-DFW`, `EYW-DFW`, `DFW-MDT`, `ASE-ATL`, `SFO-ASE`); **MIA (`+14.30m`)**, **DFW (`+13.91m`)**, and **CLT (`+13.90m`)** topped origin delays.
- **Delay Cascade Mechanism:** Evening departures at `20:00` (`+15.47m`) average `17.7` minutes worse than `05:00` (`-2.24m`), driven by **Late-Arriving Aircraft (`40.44%`)** and **Carrier (`34.51%`)** delay minutes.
