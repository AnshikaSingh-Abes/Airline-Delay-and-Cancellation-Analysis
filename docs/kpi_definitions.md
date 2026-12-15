# Formal KPI Definitions & Business Logic Dictionary

This document establishes the **single source of truth** for every metric calculated across **Python (`src/kpi_analysis.py`)**, **Oracle SQL (`sql/05_business_analysis_queries.sql` & `sql/06_create_views.sql`)**, and **Power BI DAX (`powerbi/dax_measures.md`)**.

---

## 1. Flight Volume & Operational Status KPIs

| KPI Name | Formula | Numerator | Denominator | Filters / Exclusions | Business Interpretation |
|---|---|---|---|---|---|
| **Total Scheduled Flights** | `COUNT(FLIGHT_KEY)` | All flight records in `FACT_FLIGHTS` | N/A | None (`Completed + Diverted + Cancelled`) | Total scheduled network capacity offered. |
| **Total Operated Flights** | `SUM(CASE WHEN IS_CANCELLED = 0 THEN 1 ELSE 0 END)` | Non-cancelled flights (`Completed + Diverted`) | N/A | Excludes `IS_CANCELLED = 1` | Flights that actually departed from the gate (`DepTime` populated). |
| **Completed Flights** | `SUM(CASE WHEN FLIGHT_STATUS = 'Completed' THEN 1 ELSE 0 END)` | Flights neither cancelled nor diverted | N/A | Excludes `Cancelled` and `Diverted` | Flights that reached their scheduled destination with valid `ARR_DELAY_MIN`. |
| **Total Cancelled Flights** | `SUM(IS_CANCELLED)` | Flights with `IS_CANCELLED = 1` | N/A | `IS_CANCELLED = 1` | Scheduled legs cancelled before completion. |
| **Total Diverted Flights** | `SUM(IS_DIVERTED)` | Flights with `IS_DIVERTED = 1` | N/A | `IS_DIVERTED = 1` | Operated legs diverted to an alternate airport. |

---

## 2. Cancellation & On-Time Performance Rates

| KPI Name | Formula | Numerator | Denominator | Filters / Exclusions | Business Interpretation |
|---|---|---|---|---|---|
| **Cancellation Rate (%)** | `(Cancelled Flights / Total Scheduled Flights) * 100` | `SUM(IS_CANCELLED)` | `COUNT(FLIGHT_KEY)` (must retain cancelled flights!) | None | Percentage of scheduled legs cancelled; primary schedule reliability measure. |
| **Diversion Rate (%)** | `(Diverted Flights / Total Operated Flights) * 100` | `SUM(IS_DIVERTED)` | `SUM(CASE WHEN IS_CANCELLED = 0 THEN 1 ELSE 0 END)` | Excludes cancelled legs from denominator | Share of operated departures that diverted en route. |
| **On-Time Arrival Rate (%)** | `(Completed Flights with ARR_DELAY_MIN < 15 / Completed Flights with Valid ARR_DELAY_MIN) * 100` | `SUM(CASE WHEN IS_ON_TIME = 1 THEN 1 ELSE 0 END)` | `COUNT(ARR_DELAY_MIN)` (where `IS_CANCELLED = 0 AND IS_DIVERTED = 0`) | Excludes cancelled and diverted flights from arrival-delay denominator (see Note 1) | Industry-standard USDOT **A14** punctuality rate (arrival strictly `< 15` minutes after CRS schedule). |

> **Note 1 (BTS Benchmark Scope Distinction):** In our core KPI layer, `On-Time Arrival Rate (%)` measures punctuality across *operated completed flights with valid arrival delay* (`ARR_DELAY_MIN IS NOT NULL`), matching the prompt's formal definition. In contrast, the USDOT *Air Travel Consumer Report (ATCR)* includes cancelled and diverted flights as "not on time" in its denominator (`Total Scheduled Flights`). Both definitions are explicitly reconciled in `reports/benchmark_verification.md`.

---

## 3. Delay Metrics (Strictly Separating Net Delay vs. Delayed-Only Penalty)

| KPI Name | Formula | Numerator | Denominator | Filters / Exclusions | Business Interpretation |
|---|---|---|---|---|---|
| **Average Arrival Delay (min)** | `AVG(ARR_DELAY_MIN)` | `SUM(ARR_DELAY_MIN)` | `COUNT(ARR_DELAY_MIN)` (`IS_CANCELLED = 0 AND ARR_DELAY_MIN IS NOT NULL`) | **Preserves negative delays** (early arrivals); excludes `NULL` on cancelled & diverted flights | Net expected arrival variance across all completed operations. |
| **Average Departure Delay (min)** | `AVG(DEP_DELAY_MIN)` | `SUM(DEP_DELAY_MIN)` | `COUNT(DEP_DELAY_MIN)` (`IS_CANCELLED = 0 AND DEP_DELAY_MIN IS NOT NULL`) | **Preserves negative delays** (early departures); excludes cancelled legs | Net expected departure variance across operated flights. |
| **Average Arrival Delay — Delayed Flights Only (min)** | `AVG(CASE WHEN ARR_DELAY_MIN >= 15 THEN ARR_DELAY_MIN END)` | `SUM(ARR_DELAY_MIN)` where `ARR_DELAY_MIN >= 15` | `COUNT` of flights with `ARR_DELAY_MIN >= 15` | Strictly `ARR_DELAY_MIN >= 15` only | Severity of disruption **when a flight actually suffers an A14 delay**. Never mixed with all-flight Average Arrival Delay. |
| **Average Positive Arrival Delay Penalty (min)** | `AVG(ARR_DELAY_POS_MIN)` | `SUM(GREATEST(ARR_DELAY_MIN, 0))` | `COUNT(ARR_DELAY_MIN)` | Clamps early arrivals to `0` (`BTS ArrDelayMinutes`) | Measures pure lateness burden across completed flights without early-arrival offset. |

---

## 4. Route Performance & Delay Severity Classification

- **Route Performance Ranking:**
  - Directed airport pairs (`ORIGIN-DEST`) are ranked descending by **Average Arrival Delay (min)** and accompanied by **Completed Flights**, **Total Scheduled Flights**, **On-Time Rate (%)**, and **Cancellation Rate (%)**.
  - **Minimum Flight Volume Threshold:** To prevent seasonal/charter low-volume routes (e.g., 1–10 flights/year) from distorting rankings, route rankings apply a configurable minimum threshold of **`>= 300` completed flights in 2024** (roughly ~6 flights/week; tested for sensitivity at `100` and `500` in SQL/Python).
- **Delay Severity Buckets (`DELAY_SEVERITY`):**
  - `Early (<0m)`: `FLIGHT_STATUS = 'Completed' AND ARR_DELAY_MIN < 0`
  - `On Time (0-14m)`: `FLIGHT_STATUS = 'Completed' AND ARR_DELAY_MIN >= 0 AND ARR_DELAY_MIN < 15`
  - `Minor (15-44m)`: `FLIGHT_STATUS = 'Completed' AND ARR_DELAY_MIN >= 15 AND ARR_DELAY_MIN < 45`
  - `Moderate (45-119m)`: `FLIGHT_STATUS = 'Completed' AND ARR_DELAY_MIN >= 45 AND ARR_DELAY_MIN < 120`
  - `Severe (120m+)`: `FLIGHT_STATUS = 'Completed' AND ARR_DELAY_MIN >= 120`
  - `Not Applicable`: `Cancelled` or `Diverted` flights (`ARR_DELAY_MIN IS NULL`)
