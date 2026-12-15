# Technical Methodology & Data Architecture

## 1. End-to-End Pipeline Architecture
The analytical platform follows a reproducible four-layer **Medallion-style** data pipeline:

1. **Bronze Layer (`data/raw/` — Immutable Source Archives):**
   - `src/acquire_data.py` downloads 12 monthly USDOT/BTS 2024 ZIP archives (`337.90 MB` zipped / `3,053.56 MB` CSV) and stores provenance in `acquisition_metadata.json` alongside verified carrier metadata (`airline_lookup_2024.csv`). Raw archives are never modified.
2. **Silver / Profiling & Cleaning Layer (`src/eda_profiling.py`, `src/data_cleaning.py`, `src/data_validation.py`):**
   - Streams all `7,079,061` records in `300,000`-row chunks to avoid memory exhaustion.
   - Enforces business-aware cleaning rules across all 8 edge cases, validates post-clean invariants on every chunk, and outputs a Star Schema into `data/processed/` (`dim_date.csv`, `dim_airline.csv`, `dim_airport.csv`, `dim_route.csv`, `fact_flights.parquet`).
3. **Gold / Warehouse Layer (`sql/01_create_tables.sql` .. `06_create_views.sql`, `src/database_loader.py`):**
   - Oracle-compatible Star Schema DDL, PK/FK/CHECK constraints, analytical B-tree indexes, `python-oracledb` batch loader (`--dry-run` validated), data-quality verification SQL, 18 business queries, and 5 BI views.
4. **Consumption & Verification Layer (`src/kpi_analysis.py`, `tests/`, `powerbi/`, `reports/`):**
   - Standardized KPI computation across Python, Oracle SQL, and Power BI DAX, verified by automated `pytest` suites and official USDOT/BTS 2024 Air Travel Consumer Report benchmark comparisons.

---

## 2. Star Schema Design Rationale

### Fact Table Grain
- **`FACT_FLIGHTS` Grain:** **One row per scheduled flight leg** (`7,079,061` rows in 2024).
- Maintaining the finest operational grain (rather than pre-aggregating by day or route) enables exact calculation of cancellation denominators, percentile/severity distributions, departure-hour propagation (`0..23`), and dynamic cross-filtering across airlines, airports, and dates in Power BI.

### Dimension Tables & Surrogate Keys
- **`DIM_DATE` (`366` rows):** Integer surrogate `DATE_KEY` (`YYYYMMDD`) supports fast numeric joins and clean time-intelligence slicing (`YEAR_NUM`, `QUARTER_NUM`, `MONTH_NUM`, `DAY_OF_WEEK`, `IS_WEEKEND`).
- **`DIM_AIRLINE` (`15` rows):** Surrogate `AIRLINE_KEY` isolates reporting carrier names (`AIRLINE_NAME`, `CARRIER_GROUP`) from historical IATA code reuse (`MQ` -> Envoy Air, `OH` -> PSA Airlines).
- **`DIM_AIRPORT` (`348` rows — Role-Playing Dimension):** Single conformed airport dimension joined twice to `FACT_FLIGHTS` via `ORIGIN_AIRPORT_KEY` (active) and `DEST_AIRPORT_KEY` (role-playing via SQL alias or Power BI `USERELATIONSHIP()`, plus `VW_DIM_DEST_AIRPORT` view).
- **`DIM_ROUTE` (`6,805` rows):** Conformed directed airport-pair dimension (`ORIGIN-DEST`, `DISTANCE_MILES`, `DISTANCE_GROUP`) supporting direct route slicing and drill-down (`ORIGIN_CODE` -> `DEST_CODE`).

### Why Star Schema Over Normalized 3NF for Analytics
A Star Schema minimizes join depth (`1` hop from `FACT_FLIGHTS` to any dimension), optimizes Oracle bitmap/B-tree index star transformations and Power BI VertiPaq columnar compression, and guarantees consistent denominators across all BI visuals.
