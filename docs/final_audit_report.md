# Final Portfolio-Readiness Audit Report

**Audit Date:** 2026-12-15  
**Repository:** `Airline-Delay-and-Cancellation-Analysis` (2024 U.S. BTS Flight Operations, `7,079,061` records)

---

## 1. Completed Audit Tasks
1. **Code Quality Audit (`src/*.py`):** Reviewed all 8 Python modules (`acquire_data.py`, `eda_profiling.py`, `eda_charts.py`, `data_validation.py`, `data_cleaning.py`, `generate_diagrams.py`, `database_loader.py`, `kpi_analysis.py`) for duplication, null-safety, portability, and error handling.
2. **Automated Testing & Loader Dry-Run (`tests/*.py`, `src/database_loader.py`):** Compiled all 10 Python source/test files, ran the full `pytest` suite, and executed the `python-oracledb` batch loader in `--dry-run` mode across all Star Schema CSVs and Parquet row groups.
3. **GitHub README & Portfolio Documentation (`README.md`, `docs/*.md`):** Enhanced [README.md](../README.md) with architecture flow, full clickable links to all 8 charts and documentation files, explicit pending notices for Power BI `.pbix` and live Oracle DB execution, and added [docs/project_highlights.md](project_highlights.md) plus pipeline/Star Schema architecture explanations in [docs/final_project_report.md](final_project_report.md).
4. **Demo & Interview Preparation (`demo/demo_script.md`):** Authored a 3-minute demonstration script, an edge-case quick-reference table (cancelled flights, diverted flights, negative delays, overnight flights, `2400` timestamps), and 10 project-specific interview Q&As.
5. **Repository Hygiene & `.gitignore` Audit:** Verified `0` broken relative Markdown links, `0` hardcoded `C:\Users` or `file:///` paths in repository files, and `0` large raw ZIPs, `.parquet` files, `.env`/credentials, or cache artifacts tracked in Git.

---

## 2. Issues Identified & Fixed
| Area | Issue Found | Fix Applied |
|---|---|---|
| **Code Duplication** | `get_raw_zips()` was duplicated between `src/eda_profiling.py` and `src/data_cleaning.py`. | Extracted shared `get_raw_zips(raw_dir, year)` into `src/data_validation.py` and reused it in both scripts. |
| **Null-Safety Bug** | `src/eda_profiling.py` cast `int(row["Flight_Number_Reporting_Airline"])` without guarding against the 1 null raw `Flight_Number`. | Added `pd.notna(...)` ternary guards in duplicate-sample and extreme-delay sampling blocks. |
| **Input & File Error Handling** | `acquire_data.py`, `eda_charts.py`, `data_cleaning.py`, `database_loader.py`, and `kpi_analysis.py` lacked explicit pre-flight file/argument checks. | Added clear `FileNotFoundError` / `ValueError` guards (month range `1..12`, positive `chunk_size`/`batch_size`, required CSV/JSON/Parquet checks). |
| **Dependencies** | `requirements.txt` omitted `pyarrow` even though Parquet ETL, KPI, loader, and tests require it. | Added `pyarrow>=15.0.0` to `requirements.txt`. |
| **Broken / Non-Portable Links** | `reports/benchmark_verification.md` and `reports/phase2_eda_summary.md` had local `file:///C:/Users/...` paths; `docs/project_highlights.md` had `file:../sql/...`. | Replaced all with standard relative Markdown paths (`0` broken links remaining). |
| **Git Tracking & `.gitignore`** | `data/raw/*.csv` ignored `data/raw/airline_lookup_2024.csv` (`1.3 KB`), which `src/data_cleaning.py` requires on a fresh clone. | Added `!data/raw/airline_lookup_2024.csv` exception plus `sqlnet.log`, `*.tmp`, and `*.bak` exclusions in `.gitignore`. |
| **SQL & Power BI Parity** | `sql/05_business_analysis_queries.sql` lacked explicit queries for Cancellation Codes (`A`–`D`), Delay Cause Minutes, and Top Origin Cancel Rates; `powerbi/dax_measures.md` used `[ThresholdValue]` instead of `[Route Threshold]`. | Added `Q13b`, `Q5b`, and `Q17b` to `sql/05_business_analysis_queries.sql` and aligned `Min Route Flight Threshold` in `powerbi/dax_measures.md`. |

---

## 3. Observed Verification Evidence
- **Python Compilation (`python -m py_compile` across all 10 `.py` files):** Exited `0` with zero syntax errors.
- **Automated Test Suite (`pytest -v tests/` on Python `3.14.2`, `pytest 9.2.0`):** **`6 passed in 1.65s`**:
  - `tests/test_data_quality.py::test_edge_cases_unit_cleaning` — **PASSED**
  - `tests/test_data_quality.py::test_hhmm_and_status_helpers` — **PASSED**
  - `tests/test_data_quality.py::test_processed_star_schema_integrity` — **PASSED** (`7,079,061` rows, `0` orphan FKs, `4,318,552` negative arr delays, `96,315` cancelled, `17,499` diverted)
  - `tests/test_kpi_validation.py::test_python_eda_and_star_schema_kpi_reconciliation` — **PASSED** (`15` airlines & `12` months exact match)
  - `tests/test_kpi_validation.py::test_three_airline_official_dot_atcr_benchmark` — **PASSED** (`HA`, `WN`, `B6` within `0.04 pp`)
  - `tests/test_kpi_validation.py::test_oracle_sql_syntax_purity` — **PASSED** (`6` SQL files verified)
- **Oracle Loader Dry-Run (`python src/database_loader.py --dry-run`):** Exited `0` in `50s`:
  - `DIM_DATE`: `366` rows validated
  - `DIM_AIRLINE`: `15` rows validated
  - `DIM_AIRPORT`: `348` rows validated
  - `DIM_ROUTE`: `6,805` rows validated
  - `FACT_FLIGHTS`: `7,079,061` rows validated across `29` Parquet row groups
- **Markdown Link & Path Scan:** `0` broken relative links across all `.md` files; `0` hardcoded local paths (`C:\Users` / `file:///`) in source, SQL, Power BI, or documentation files.
- **Git Exclusion Check:** Raw BTS ZIPs (`data/raw/*.zip`), processed Parquet (`data/processed/*.parquet`), processed CSVs (`data/processed/*.csv`), `.env`, `*.ora`, `wallet/`, `__pycache__/`, and `.pytest_cache/` remain excluded by `.gitignore`.

---

## 4. Remaining Manual Tasks (Blocked by Missing Local Software / User Action)
1. **Live Oracle Database Execution:** No Oracle Database server or `oracledb` driver is installed locally. Run `sql/01`–`02`, `python src/database_loader.py`, and `sql/03`–`06` against your Oracle 19c/21c/23ai instance.
2. **Power BI Desktop `.pbix` Creation:** `PBIDesktop.exe` is not installed locally. Assemble the 5-page dashboard in Power BI Desktop using [powerbi/implementation_checklist.md](../powerbi/implementation_checklist.md), [powerbi/dax_measures.md](../powerbi/dax_measures.md), [powerbi/theme.json](../powerbi/theme.json), and `data/processed/`.
3. **GitHub Remote Push:** Excluded per user restriction (`Do not push anything to GitHub or change Git remotes`); review `git status` and push from your local Git workflow when ready.
