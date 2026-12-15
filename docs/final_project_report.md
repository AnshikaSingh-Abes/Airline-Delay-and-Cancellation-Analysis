# Airline Delay and Cancellation Analysis — Final Project Report

**Author / Analyst Portfolio Project:** End-to-End Aviation Operations Analytics  
**Reporting Period:** Full Calendar Year 2024 (`2024-01-01` to `2024-12-31`)  
**Technology Stack:** Python (`pandas`, `numpy`, `pyarrow`, `matplotlib`, `seaborn`, `pytest`) • Oracle SQL (`python-oracledb`, DDL/CTEs/Views) • Microsoft Power BI (DAX & Star Schema)

---

## 1. Introduction
Commercial air travel depends on tightly synchronized schedules linking aircraft, flight crews, airport gates, and airspace capacity. This project delivers a complete, reproducible, enterprise-grade Data Analytics solution analyzing **7,079,061 U.S. domestic scheduled flight records** from Calendar Year **2024**, transforming `3.05 GB` of raw federal aviation CSV archives into a normalized Star Schema warehouse, validated Oracle SQL analytical layer, executive Power BI specification, and evidence-backed operational recommendations.

## 2. Industry Background
Under **14 CFR Part 234** (*Airline Service Quality Performance*), U.S. certificated passenger carriers accounting for at least `0.5%` of total domestic scheduled-service passenger revenue must report detailed flight-level timing, delay causes, cancellations, and diversions to the U.S. Department of Transportation (USDOT) Bureau of Transportation Statistics (BTS). In 2024, `15` operating carriers reported across `348` domestic airports and `6,805` directed airport-pair routes.

## 3. Problem Statement
Flight delays and cancellations erode passenger satisfaction, disrupt downstream aircraft rotations, overload airport tarmac/gate infrastructure, and impose high irregular-operations (IROPS) recovery costs. Management requires reliable answers to seven operational questions:
1. Which airlines exhibit the highest and lowest average arrival delays?
2. Which origin and destination airports experience the heaviest congestion and cancellations?
3. Which high-volume routes rank as the worst operational bottlenecks?
4. In which months do cancellation rates spike, and why?
5. How frequently are flights cancelled versus operated or diverted?
6. Which carriers, hubs, and routes require immediate operational intervention?
7. What temporal patterns (month, day of week, departure hour) govern delay propagation?

## 4. Objectives and Scope
- **Scope:** Full Calendar Year **2024** (`366` days, leap year) covering all `15` Part 234 reporting operating carriers (`9E`, `AA`, `AS`, `B6`, `DL`, `F9`, `G4`, `HA`, `MQ`, `NK`, `OH`, `OO`, `UA`, `WN`, `YX`).
- **Objectives:** Build a memory-safe chunked Python ETL pipeline; preserve domain edge cases (negative delays, cancelled/diverted null rules, `2400` midnight clocks); implement a 5-table Oracle SQL Star Schema; reconcile KPIs between Python, SQL, and official USDOT *Air Travel Consumer Report* benchmarks; design a 5-page Power BI executive dashboard; and deliver actionable business recommendations.

## 5. Dataset Description
- **Dataset:** *Reporting Carrier On-Time Performance (1987–present)*
- **Source Organization:** USDOT Bureau of Transportation Statistics (BTS)
- **Raw Volume:** `12` monthly ZIP archives (`337.90 MB` zipped; `3,053.56 MB` / `3,201,887,863` bytes uncompressed CSV), **`7,079,061` rows**, **`109` usable columns** (`110` raw CSV header slots due to trailing commas).
- **Selected Core Fields:** `49` raw fields spanning calendar keys, carrier codes, origin/destination airport attributes, scheduled/actual HHMM times, departure/arrival delays, cancellation codes, diversion indicators, elapsed/air/taxi times, distance, and 5 BTS delay-cause categories. Full documentation is provided in [docs/data_dictionary.md](data_dictionary.md).

## 6. Data Acquisition Methodology
`src/acquire_data.py` attempts the official BTS TranStats PREZIP endpoint (`https://transtats.bts.gov/PREZIP/...`) first and automatically falls back to the verbatim original-ZIP public mirror (`clickhouse-public-datasets/ontime/original/` on AWS S3) because direct automated HTTP/TLS requests to `transtats.bts.gov` currently terminate with `ConnectionResetError(10054)`. Calendar Year **2024** was selected over 2025 because months `2025-08` through `2025-12` in the archive are `0`-byte placeholders, whereas all 12 months of 2024 are complete and have published USDOT annual benchmarks. Raw ZIPs remain untouched in `data/raw/` with provenance recorded in `data/raw/acquisition_metadata.json`.

## 7. Data Cleaning and Preprocessing
Implemented via `src/data_cleaning.py` and `src/data_validation.py` in two memory-efficient passes (`300,000`-row chunks):
- **Pass 1 (Dimension Construction):** Extracted unique conformed records for `DIM_DATE` (`366`), `DIM_AIRLINE` (`15`, enriched with verified 2024 DOT carrier names resolving legacy code reuse where `MQ` = *Envoy Air* and `OH` = *PSA Airlines Inc.*), `DIM_AIRPORT` (`348`), and `DIM_ROUTE` (`6,805`).
- **Pass 2 (Fact Cleaning & Parquet Export):** Standardized string casing, formatted valid `HHMM` clocks (preserving `'2400'` and normalizing `CRS_DEP_HOUR` `24 -> 0`), checked cross-chunk 64-bit hashes for duplicates (`0` found), preserved legitimate negative delays (`4,318,552` early arrivals down to `-126` min; `4,076,900` early departures down to `-96` min), retained all `96,315` cancelled flights and `17,499` diverted flights with `ARR_DELAY_MIN = NULL`, flagged `3` minor source schedule anomalies (`IS_VALID_SCHEDULE_FLAG = 0`) without dropping rows, and streamed `7,079,061` rows to `data/processed/fact_flights.parquet` (`191.28 MB` Snappy Parquet — a `93.7%` compression reduction).

## 8. Data Quality Assessment
Full audit results are documented in [reports/data_quality_report.md](../reports/data_quality_report.md). Key findings:
- **Zero Duplicates & Zero Invalid Dates:** `0` exact duplicates, `0` natural-key duplicates, `0` invalid dates, `0` invalid HHMM times.
- **Structurally Meaningful Nulls:** `DepTime` is null on `92,659` unoperated cancelled legs (while `3,656` cancelled flights actually pushed back before cancellation). `ArrDelay` is null on `113,814` flights = `96,315` cancelled + `17,499` diverted. Delay causes (`CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay`) are populated exclusively for `1,449,964` flights with `ArrDelay >= 15`.
- **Automated Enforcement:** `tests/test_data_quality.py` validates every chunk and all 8 edge cases.

## 9. Pipeline Architecture & Star Schema Design
The platform uses a four-layer Medallion-style pipeline ([docs/methodology.md](methodology.md)):
1. **Bronze (`data/raw/`):** Immutable monthly BTS ZIP archives + verified carrier lookup ([airline_lookup_2024.csv](../data/raw/airline_lookup_2024.csv)).
2. **Silver (`data/processed/`):** Memory-safe chunked cleaning and validation producing `fact_flights.parquet` (`191.28 MB`) and 4 conformed dimension CSVs.
3. **Gold (`sql/`):** Oracle Star Schema DDL, PK/FK/CHECK constraints, B-tree indexes, `python-oracledb` batch loader, and BI views.
4. **Consumption & Verification (`src/kpi_analysis.py`, `tests/`, `powerbi/`):** Reconciled KPIs, automated `pytest` checks, DOT ATCR benchmark matching, and Power BI DAX/layout specs.

The warehouse models a 5-table **Star Schema** at a grain of **one scheduled flight leg (`FLIGHT_KEY`)**—keeping join depth to one hop while supporting exact cancellation denominators, percentile severity buckets, and hourly delay propagation:
- **`FACT_FLIGHTS` (`7,079,061` rows, `45` columns):** Surrogate PK `FLIGHT_KEY`, 5 foreign keys, timing, delay metrics, status/severity classifications, and BTS delay causes.
- **`DIM_DATE` (`366` rows):** Surrogate `DATE_KEY` (`YYYYMMDD`), calendar hierarchy, `IS_WEEKEND`.
- **`DIM_AIRLINE` (`15` rows):** Surrogate `AIRLINE_KEY`, `AIRLINE_CODE`, `DOT_AIRLINE_ID`, `AIRLINE_NAME`, `CARRIER_GROUP`.
- **`DIM_AIRPORT` (`348` rows — Role-Playing):** Single conformed airport entity supporting both `ORIGIN_AIRPORT_KEY` and `DEST_AIRPORT_KEY` (via SQL alias or Power BI `USERELATIONSHIP()`), avoiding duplicate airport tables.
- **`DIM_ROUTE` (`6,805` rows):** Surrogate `ROUTE_KEY`, `ROUTE_CODE` (`ORIGIN-DEST`), `DISTANCE_MILES`, `DISTANCE_GROUP`.

Portfolio summaries and audit evidence are also available in [docs/project_highlights.md](project_highlights.md) and [docs/final_audit_report.md](final_audit_report.md).

## 10. ER Diagram and Star Schema
Both structural diagrams were generated programmatically from the verified schema (`src/generate_diagrams.py`):
- Star Schema Architecture: [docs/star_schema.png](star_schema.png)
- Relational ER Diagram: [docs/er_diagram.png](er_diagram.png)
- Architectural rationale: [docs/methodology.md](methodology.md)

## 11. Oracle SQL Implementation
All SQL scripts use pure Oracle Database syntax (`NUMBER`, `VARCHAR2`, `DATE`, `SYSTIMESTAMP`, `NVL`, `NULLIF`, `FETCH FIRST N ROWS ONLY`, `MERGE INTO`, `RANK() OVER`, `LAG() OVER`):
- `sql/01_create_tables.sql` — DDL for all 5 tables.
- `sql/02_create_constraints.sql` — PKs, Unique Keys, 7 FKs, 13 `CHECK` constraints, and 7 B-tree analytical indexes.
- `sql/03_load_data.sql` & `src/database_loader.py` — `python-oracledb` thin-mode transactional loader (`--dry-run` validated against all `7,079,061` Parquet rows and dimension CSVs; live Oracle DB execution pending local/cloud Oracle instance).
- `sql/04_data_quality_checks.sql` — Post-load integrity verification.
- `sql/05_business_analysis_queries.sql` — All analytical queries (overall, airline, origin/destination airport delays & cancel rates, monthly/DoW/hourly trends, top-5 worst routes, delay severity, cancellation codes A–D, BTS delay cause minutes, and YoY template).
- `sql/06_create_views.sql` — 5 reusable BI views.

## 12. KPI Definitions
Formal numerator, denominator, exclusion, and business rules are standardized in [docs/kpi_definitions.md](kpi_definitions.md):
- **Cancellation Rate (%)** = `Cancelled / Total Scheduled * 100` (`1.3606%`).
- **Average Arrival Delay (min)** = `AVG(ARR_DELAY_MIN)` across `6,965,247` completed flights (`+7.0982` min; preserves negatives).
- **Average Departure Delay (min)** = `AVG(DEP_DELAY_MIN)` across `6,982,746` operated departures (`+12.6451` min).
- **On-Time Rate (%)** = `Completed ARR_DELAY_MIN < 15 / Completed Valid * 100` (`79.1828%`), cleanly separated from DOT ATCR's scheduled-denominator rate (`77.9098%`) and `Avg Arrival Delay - Delayed Flights Only` (`+71.5844` min).

## 13. Exploratory Data Analysis
Executed across all 12 monthly archives (`reports/eda_profile_2024.json`, `notebooks/01_data_exploration_and_cleaning.ipynb`):
- Delay distributions are strongly right-skewed: median `ArrDelay` is **`-6.0` min** (`62.00%` of completed arrivals arrive early), whereas mean `ArrDelay` is **`+7.10` min** (`P95 = 83m`, `P99 = 215m`, `max = 3,803m`).
- Among `96,315` cancelled flights, Weather (`B`, `55.66%`) and Carrier (`A`, `32.11%`) account for `87.77%` of cancellations.
- Among `1,449,964` delayed (`>=15m`) flights, **Late-Arriving Aircraft (`40.44%`)** and **Carrier (`34.51%`)** account for `74.95%` of total attributed delay minutes.

## 14. Power BI Dashboard Design
Because Power BI Desktop (`PBIDesktop.exe`) is not installed in this environment, no fake `.pbix` was created. Complete production-ready BI deliverables reside in `powerbi/`:
- [powerbi/theme.json](../powerbi/theme.json) — Corporate palette distinguishing early (`#008080` teal) vs. severely delayed (`#C0392B` crimson) flights.
- [powerbi/dax_measures.md](../powerbi/dax_measures.md) — Complete DAX measure library including `USERELATIONSHIP()` role-playing airport measures.
- [powerbi/dashboard_design_guide.md](../powerbi/dashboard_design_guide.md) — 5-page executive layout (*Executive Overview*, *Airline Performance*, *Airport Performance*, *Route Analysis*, *Time-Based Analysis*) with slicers, drill-downs, cross-filtering, and tooltip specs.
- [powerbi/implementation_checklist.md](../powerbi/implementation_checklist.md) — Step-by-step build and validation checklist for Power BI Desktop assembly.

## 15. Findings and Insights
Detailed numerical evidence is documented in [reports/business_insights.md](../reports/business_insights.md):
1. **Carrier Dispersion:** **Republic (`YX`)** achieved the lowest average arrival delay (`-1.79` min, `85.93%` on-time) and **Southwest (`WN`)** / **Delta (`DL`)** posted the lowest cancellation rates (`0.83%` / `0.91%`). **American (`AA`)** (`+15.31` min, `73.87%` on-time) and **Frontier (`F9`)** (`+15.25` min, `71.26%` on-time, `2.32%` cancel rate) trailed the industry.
2. **Airport Bottlenecks (`>=10k` flights):** **MIA (`+14.30m`)**, **DFW (`+13.91m`)**, and **CLT (`+13.90m`)** topped origin arrival delays; **DFW (`+13.91m`)** and **SFO (`+13.18m`, `70.16%` on-time)** topped destination delays; **SRQ (`3.52%`)**, **AVL (`3.12%`)**, **TPA (`2.53%`)**, and **EWR (`2.52%`)** posted the highest cancellation rates.
3. **Top 5 Worst Routes (`>=300` completed flights):** **`JAC-DFW` (`+56.27m`)**, **`EYW-DFW` (`+53.85m`)**, **`DFW-MDT` (`+46.88m`)**, **`ASE-ATL` (`+42.23m`, `6.11%` cancel)**, and **`SFO-ASE` (`+41.23m`, `4.79%` cancel)**.
4. **Seasonality:** **January (`3.73%` cancel)** and **July (`2.90%` cancel, `+18.09m` avg arrival delay)** were the most disrupted months; **October (`-1.28m`, `86.80%` on-time)** and **November (`-0.32m`, `0.46%` cancel)** were the best.
5. **Diurnal Cascade:** Early morning departures (`05:00–06:59`) arrive early (`-2.2m`), climbing steadily to **`+15.47` min** at **`20:00–20:59`**; **Tuesday (`+4.39m`)** and **Wednesday (`+4.83m`)** outperform **Friday (`+9.61m`)** and **Sunday (`+8.77m`)**.

## 16. Business Recommendations
1. **Break Late-Aircraft Cascades:** Add `10–15` minute mid-day turn buffers (`12:00–15:00`) on high-frequency aircraft tails and pre-stage spare crew reserves at `DFW`, `CLT`, and `MIA`.
2. **Retune High-Risk Resort/Hub Spokes:** Re-benchmark seasonal block times and enforce `>=45`-minute minimum connection buffers on `JAC`, `EYW`, and `ASE` hub routes (`DFW`, `ATL`, `SFO`).
3. **Seasonal Maintenance & Crew Planning:** Schedule discretionary heavy maintenance during September–November and bolster winter/summer IROPS staffing ahead of January and July peaks.
4. **Demand Smoothing:** Shift flexible leisure/corporate travel from Friday/Sunday peaks toward Tuesday/Wednesday departures.

## 17. Verification and Testing
- **Automated Tests (`pytest -v tests/`):** All `6` unit, integration, KPI reconciliation, DOT benchmark, and Oracle SQL syntax tests passed (`100%`).
- **External Benchmark Verification ([reports/benchmark_verification.md](../reports/benchmark_verification.md)):** Reconciled against official USDOT *Air Travel Consumer Report* (ATCR) benchmarks for **Hawaiian (`83.56%` vs `83.6%`)**, **Southwest (`79.94%` vs `79.9%`, cancel `0.49%` vs `0.5%`)**, and **JetBlue (`68.34%` vs `68.3%`)** in December 2024 (all within `0.04` pp), plus Full-Year 2024 cancellation rate (`1.36%` vs `1.4%`) and scheduled-denominator on-time rate (`77.91%` vs `78.10%`).

## 18. Remaining Manual Steps
1. **Live Oracle Warehouse Load & Query Run:** Connect to an Oracle 19c/21c/23ai database (`ORACLE_USER`, `ORACLE_PASSWORD`, `ORACLE_DSN`), install `oracledb`, run `sql/01`–`02`, execute `python src/database_loader.py`, and run `sql/03`–`06`.
2. **Power BI `.pbix` Compilation:** Open Power BI Desktop on Windows, import `data/processed/dim_*.csv` + `fact_flights.parquet`, and follow [powerbi/implementation_checklist.md](../powerbi/implementation_checklist.md).
3. **GitHub Remote Push:** Add the authenticated GitHub remote (`origin`) and push the committed repository (`git push -u origin main`).

## 19. Limitations
- **Single Calendar Year:** Covers 2024 only (`Q18` YoY SQL query is multi-year ready once 2023/2025 full-year archives are ingested).
- **Operating vs. Marketing Carrier Granularity:** Raw Part 234 files track operating carriers rather than marketing-brand codeshare rollups.
- **Diversion Arrival Delays:** BTS leaves `ArrDelay` null for all `17,499` diverted flights.
- **Local Environment Constraints:** Live Oracle Database execution and `.pbix` compilation require external Oracle DB and Windows Power BI Desktop installations unavailable on the build host.

## 20. Future Scope
- Ingest multi-year BTS archives (2019–2025) to unlock multi-year YoY trend analysis and seasonal forecasting.
- Integrate NOAA hourly airport weather METAR observations (`wind`, `ceiling`, `thunderstorms`) to separate weather causality from carrier scheduling slack.
- Connect Power BI DirectQuery directly to an Oracle Autonomous Database / Oracle 23ai Free instance running `sql/06_create_views.sql`.

## 21. Conclusion
This project demonstrates an end-to-end, industry-grade analytics workflow: transforming over 7 million raw federal aviation records into a clean Star Schema, validating every domain nuance with automated tests, reconciling external government benchmarks, and translating verified SQL/Python metrics into concrete airline and airport operational strategies.

## 22. References
1. U.S. Department of Transportation, Bureau of Transportation Statistics (BTS), *Reporting Carrier On-Time Performance (1987–present)*: https://www.transtats.bts.gov/Tables.asp?QO_VQ=EFD
2. U.S. Department of Transportation, *Air Travel Consumer Reports (2024)*: https://www.transportation.gov/individuals/aviation-consumer-protection/air-travel-consumer-reports-2024
3. 14 CFR Part 234 — *Airline Service Quality Performance Reports*: https://www.bts.gov/browse-statistical-products-and-data/bts-publications/airline-service-quality-performance-234-time
4. ClickHouse Public Datasets Verbatim BTS Mirror: `https://clickhouse-public-datasets.s3.amazonaws.com/ontime/original/`
