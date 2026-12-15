# Airline Delay and Cancellation Analysis (2024 U.S. BTS Flight Operations)

An industry-grade, end-to-end Data Analytics portfolio project analyzing **7,079,061 U.S. domestic commercial flights** across **15 airlines**, **348 airports**, and **6,805 routes** for Full Calendar Year **2024** using **Python, Oracle SQL, Pytest, and Microsoft Power BI**.

---

## 1. Business Problem
Flight delays and cancellations directly impact passenger satisfaction, airline crew/aircraft rotations, airport gate capacity, and carrier profitability. This project builds a reconciled, reproducible analytical platform to answer:
- Which airlines have the highest and lowest average arrival delays and cancellation rates?
- Which origin and destination airports drive the heaviest operational congestion?
- Which high-volume routes suffer the worst arrival delays?
- When do cancellations and delays peak across months, days of the week, and departure hours?
- What actionable operational changes reduce delay propagation and schedule disruption?

---

## 2. Project Objectives & Technology Stack
- **Python ETL & EDA:** `pandas`, `numpy`, `pyarrow` (Snappy Parquet), `matplotlib`, `seaborn`, `requests`
- **Relational Data Warehouse:** **Oracle SQL** (`NUMBER`, `VARCHAR2`, `DATE`, PK/FK/CHECK constraints, B-tree indexes, CTEs, window functions, BI views) + `python-oracledb` loader
- **BI & Visualization:** **Microsoft Power BI** (5-page dashboard specification, DAX measure library with `USERELATIONSHIP`, corporate theme)
- **Quality & Testing:** `pytest` (automated edge-case, Star Schema integrity, KPI reconciliation, DOT benchmark, and Oracle SQL syntax checks)
- **Version Control & Documentation:** Git, Markdown, Jupyter Notebook

---

## 3. Dataset Source
- **Source:** U.S. Department of Transportation (USDOT), Bureau of Transportation Statistics (BTS) — *Reporting Carrier On-Time Performance (1987–present)* (14 CFR Part 234)
- **Period:** Full Calendar Year **2024** (`2024-01-01` to `2024-12-31`, 366 days)
- **Raw Volume:** `12` monthly ZIPs (`337.90 MB` zipped / `3,053.56 MB` CSV), **`7,079,061` records**, **`109` usable columns**
- **Acquisition Details:** `src/acquire_data.py` attempts official `transtats.bts.gov/PREZIP/` first and falls back automatically to the verbatim AWS S3 original-ZIP mirror (`clickhouse-public-datasets/ontime/original/`) when TranStats resets automated requests. See [data/README.md](data/README.md) for the complete monthly inventory.

---

## 4. Repository Structure

```text
Airline-Delay-and-Cancellation-Analysis/
├── data/
│   ├── raw/                     # Untouched raw BTS 2024 ZIPs (gitignored) + acquisition_metadata.json + airline lookups
│   ├── processed/               # Cleaned dim_*.csv & fact_flights.parquet (191.28 MB, gitignored) + cleaning_metrics.json
│   └── README.md                # Dataset provenance & monthly file inventory
├── notebooks/
│   └── 01_data_exploration_and_cleaning.ipynb  # Executed EDA + cleaning verification notebook
├── src/
│   ├── acquire_data.py          # Reproducible BTS 2024 ZIP downloader & schema inspector
│   ├── eda_profiling.py         # Memory-safe chunked profiling across all 7.08M rows
│   ├── eda_charts.py            # Generates 5 Phase 2 EDA figures
│   ├── data_validation.py       # Reusable edge-case validation & classification helpers
│   ├── data_cleaning.py         # Two-pass chunked cleaner & Star Schema Parquet builder
│   ├── generate_diagrams.py     # Generates docs/er_diagram.png & docs/star_schema.png
│   ├── database_loader.py       # python-oracledb thin-mode batch loader (--dry-run supported)
│   └── kpi_analysis.py          # Columnar Parquet KPI engine (all 18 analytical queries)
├── sql/
│   ├── 01_create_tables.sql     # Oracle DDL for FACT_FLIGHTS & 4 dimensions
│   ├── 02_create_constraints.sql# PKs, UQs, FKs, CHECKs, and analytical indexes
│   ├── 03_load_data.sql         # Oracle MERGE template, stats refresh & loader guide
│   ├── 04_data_quality_checks.sql # Post-load integrity & edge-case SQL audits
│   ├── 05_business_analysis_queries.sql # 18 Oracle analytical SQL queries
│   └── 06_create_views.sql      # 5 reusable BI views
├── powerbi/
│   ├── theme.json               # Aviation executive Power BI theme
│   ├── dax_measures.md          # Complete DAX measure library
│   ├── dashboard_design_guide.md# 5-page dashboard layout, slicers, drill-downs & assembly steps
│   └── implementation_checklist.md # Concise step-by-step Power BI Desktop build checklist
├── tests/
│   ├── test_data_quality.py     # Unit & integration tests for all 8 edge cases & FK integrity
│   └── test_kpi_validation.py   # EDA/KPI reconciliation, 3-airline DOT benchmark & Oracle SQL tests
├── reports/
│   ├── figures/                 # 8 verified 200 DPI analytical charts (EDA + KPI)
│   ├── eda_profile_2024.json    # Machine-readable profiling output
│   ├── kpi_results_2024.json    # Verified KPI query results
│   ├── phase2_eda_summary.md    # Phase 2 EDA report
│   ├── data_quality_report.md   # Phase 4 data quality & edge-case audit
│   ├── benchmark_verification.md# 3-airline official USDOT ATCR reconciliation
│   └── business_insights.md     # Evidence-backed insights & operational recommendations
├── docs/
│   ├── problem_statement.md
│   ├── data_dictionary.md
│   ├── kpi_definitions.md
│   ├── methodology.md
│   ├── technical_documentation.md
│   ├── project_highlights.md      # Recruiter-ready technical & analytical highlights
│   ├── final_audit_report.md      # Final portfolio-readiness audit & verification evidence
│   ├── er_diagram.png
│   ├── star_schema.png
│   └── final_project_report.md  # Comprehensive 22-section final report
├── demo/
│   └── demo_script.md           # 3-minute demo script, edge cases & 10 interview Q&As
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 5. Architecture, Pipeline & Star Schema
```text
[Raw BTS 2024 ZIPs (338 MB / 3.05 GB CSV)]
    │  (src/eda_profiling.py — 250k chunk stream)
    ▼
[EDA Profile & Charts] ──▶ reports/eda_profile_2024.json + reports/figures/eda_*.png
    │  (src/data_cleaning.py + src/data_validation.py — 300k two-pass stream)
    ▼
[Cleaned Star Schema]  ──▶ data/processed/dim_*.csv + fact_flights.parquet (191.28 MB)
    ├──▶ Oracle SQL Warehouse (sql/01..06_*.sql + src/database_loader.py)  [Pending live DB]
    ├──▶ KPI & Benchmark Engine (src/kpi_analysis.py + tests/test_*.py)    [Verified]
    └──▶ Power BI BI Layer (powerbi/dax_measures.md + checklist)           [Pending .pbix]
```

![Star Schema](docs/star_schema.png)

- **`FACT_FLIGHTS` (`7,079,061` rows):** Grain = 1 scheduled flight leg. Links to `DIM_DATE` (`366` rows), `DIM_AIRLINE` (`15` rows), `DIM_AIRPORT` (`348` rows, **role-playing** for Origin & Destination), and `DIM_ROUTE` (`6,805` directed airport pairs).

### Key Documentation & Analytical Deliverables
- **Recruiter Highlights & Audit:** [Project Highlights](docs/project_highlights.md) • [Final Audit Report](docs/final_audit_report.md) • [3-Min Demo & 10 Interview Q&As](demo/demo_script.md)
- **Reports & Benchmarks:** [Final Project Report](docs/final_project_report.md) • [Business Insights](reports/business_insights.md) • [Data Quality Report](reports/data_quality_report.md) • [USDOT Benchmark Verification](reports/benchmark_verification.md)
- **Engineering Specs:** [Problem Statement](docs/problem_statement.md) • [KPI Definitions](docs/kpi_definitions.md) • [Data Dictionary](docs/data_dictionary.md) • [Methodology](docs/methodology.md) • [Technical Docs](docs/technical_documentation.md) • [ER Diagram](docs/er_diagram.png)
- **All 8 Charts (`reports/figures/`):** [Missingness & Cancels](reports/figures/eda_01_missingness_and_cancellations.png) • [Monthly Trends](reports/figures/eda_02_monthly_trends.png) • [Airline Comparison](reports/figures/eda_03_airline_comparison.png) • [Temporal Patterns](reports/figures/eda_04_temporal_patterns.png) • [Quantiles & Causes](reports/figures/eda_05_delay_quantiles_and_causes.png) • [Worst Routes](reports/figures/kpi_01_top5_worst_routes.png) • [Airport Performance](reports/figures/kpi_02_airport_performance.png) • [Delay Severity](reports/figures/kpi_03_delay_severity.png)

---

## 6. How to Run the Project

### A. Python Environment Setup & Pipeline Execution
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download raw 2024 BTS monthly archives (skip if data/raw/*.zip already exists)
python src/acquire_data.py --year 2024

# 3. Profile all 7.08M rows & generate EDA charts
python src/eda_profiling.py
python src/eda_charts.py

# 4. Run chunked data cleaning & build Star Schema Parquet/CSVs
python src/data_cleaning.py

# 5. Generate ER & Star Schema diagrams
python src/generate_diagrams.py

# 6. Run KPI analysis & generate KPI charts
python src/kpi_analysis.py

# 7. Execute automated tests (data quality + KPI/benchmark + Oracle SQL syntax)
pytest -v tests/
```

### B. Oracle Database Setup & SQL Execution Order
Install the Python Oracle driver (`pip install oracledb`) and configure connection credentials via environment variables (never hardcode passwords):

**PowerShell:**
```powershell
$env:ORACLE_USER="your_user"
$env:ORACLE_PASSWORD="your_password"
$env:ORACLE_DSN="localhost:1521/FREEPDB1"
```

**Bash / CMD:**
```bash
export ORACLE_USER=your_user
export ORACLE_PASSWORD=your_password
export ORACLE_DSN=localhost:1521/FREEPDB1
```

Execute scripts in strict order using SQL*Plus / SQLcl / SQL Developer:
1. `sql/01_create_tables.sql` *(creates 5 Star Schema tables)*
2. `sql/02_create_constraints.sql` *(adds PKs, UQs, 7 FKs, 13 CHECKs, and 7 B-tree indexes)*
3. Load data via `python src/database_loader.py` *(offline payload validation already verified via `python src/database_loader.py --dry-run`)*
4. `sql/03_load_data.sql` *(gathers optimizer statistics via `DBMS_STATS`)*
5. `sql/04_data_quality_checks.sql` *(post-load integrity & edge-case audits)*
6. `sql/05_business_analysis_queries.sql` *(executes all analytical & KPI queries)*
7. `sql/06_create_views.sql` *(creates 5 reusable BI views)*

### C. Power BI Setup
> **Note:** Power BI Desktop was not installed on the build environment, so no `.pbix` file or Power BI screenshot was fabricated.
1. Follow [powerbi/implementation_checklist.md](powerbi/implementation_checklist.md) and [powerbi/dashboard_design_guide.md](powerbi/dashboard_design_guide.md).
2. Apply `powerbi/theme.json`, import `data/processed/dim_*.csv` + `fact_flights.parquet` (or connect to Oracle views in `sql/06_create_views.sql`), and paste measures from [powerbi/dax_measures.md](powerbi/dax_measures.md).

---

## 7. Key Findings (Verified 2024 Metrics)

| Metric | 2024 Value |
|---|---:|
| **Total Scheduled Flights** | `7,079,061` |
| **Total Operated Flights** | `6,982,746` |
| **Completed Flights (Valid Arrival Delay)** | `6,965,247` |
| **Cancelled Flights (`Cancellation Rate`)** | `96,315` (`1.36%`) |
| **Diverted Flights** | `17,499` (`0.25%` of operated) |
| **Average Arrival Delay (Completed Flights)** | `+7.10 min` *(Median: `-6.0 min`; `62.00%` arrived early)* |
| **Average Departure Delay (Operated Flights)** | `+12.65 min` |
| **On-Time Arrival Rate (`<15 min`, Completed / Scheduled Denom.)** | `79.18%` / `77.91%` |

- **Best & Worst Airlines:** **Republic (`YX`, `-1.79m` avg arr delay, `85.93%` on-time)** and **Delta (`DL`, `+3.66m`, `82.74%` on-time, `0.91%` cancel)** led reliability; **American (`AA`, `+15.31m`, `73.87%` on-time)** and **Frontier (`F9`, `+15.25m`, `71.26%` on-time, `2.32%` cancel)** lagged.
- **Top 5 Worst Routes (`>= 300` Completed Flights):** `JAC-DFW` (`+56.27m`), `EYW-DFW` (`+53.85m`), `DFW-MDT` (`+46.88m`), `ASE-ATL` (`+42.23m`, `6.11%` cancel), `SFO-ASE` (`+41.23m`, `4.79%` cancel).
- **Peak Disruption Windows:** **January (`3.73%` cancel)** and **July (`2.90%` cancel, `+18.09m` avg arr delay)**; evening departures at **`20:00`** (`+15.47m`) deteriorate by `17.7` minutes vs. `05:00` (`-2.24m`), driven by **Late-Arriving Aircraft (`40.44%`)** and **Carrier (`34.51%`)** delay minutes.
- **DOT Benchmark Verification:** Matches official USDOT December 2024 ATCR on-time rates within `0.04 pp` for **Hawaiian (`83.56%` vs `83.6%`)**, **Southwest (`79.94%` vs `79.9%`)**, and **JetBlue (`68.34%` vs `68.3%`)**.

### Verified Analytical Charts
![Monthly Flight Volume and Cancellation Trends](reports/figures/eda_02_monthly_trends.png)
![Airline Arrival Delay and Cancellation Comparison](reports/figures/eda_03_airline_comparison.png)
![Top 10 Worst Performing Routes](reports/figures/kpi_01_top5_worst_routes.png)

---

## 8. Remaining Manual Steps
Because Oracle Database (`sqlplus`/`oracledb`) and Microsoft Power BI Desktop (`PBIDesktop.exe`) are not installed on the build environment, these steps remain manual:
1. **Oracle Live Execution:** Provision an Oracle 19c/21c/23ai instance, install `oracledb`, set `ORACLE_USER`/`ORACLE_PASSWORD`/`ORACLE_DSN`, execute `sql/01_create_tables.sql` through `sql/06_create_views.sql`, and run `python src/database_loader.py`.
2. **Power BI `.pbix` Assembly:** Open Power BI Desktop, follow [powerbi/implementation_checklist.md](powerbi/implementation_checklist.md), validate headline KPIs against `reports/kpi_results_2024.json`, and save the `.pbix` file.
3. **GitHub Push:** Authenticate with GitHub (`gh auth login` or PAT/SSH), add your remote `origin`, and run `git push -u origin main`.

---

## 9. Limitations & Future Improvements
- **Limitations:** Single-year (2024) scope; Part 234 records report operating rather than marketing carriers; `ArrDelay` is null on diverted flights in BTS schema; Oracle live execution & `.pbix` export require local Oracle/Power BI Desktop installation.
- **Future Scope:** Multi-year (2019–2025) YoY warehouse expansion, NOAA METAR weather joins, and live Oracle Autonomous Database DirectQuery connection.

---

## 10. GitHub Publishing Instructions
Large raw ZIPs (`data/raw/*.zip`) and processed outputs (`data/processed/*.parquet`, `data/processed/*.csv`) are excluded via `.gitignore` so the repository stays lightweight:
```bash
git remote add origin https://github.com/<your-username>/Airline-Delay-and-Cancellation-Analysis.git
git branch -M main
git push -u origin main
```
