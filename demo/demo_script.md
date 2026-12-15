# 5–7 Minute Portfolio Demo & Interview Presentation Script

**Target Duration:** 6 minutes (`~780` words at a steady, conversational pace)  
**Target Audience:** Hiring Managers, Lead Data Analysts, Analytics Engineering Interviewers

---

## [0:00 – 0:45] Introduction & Business Problem
> "Hi, I'm presenting my end-to-end Data Analytics portfolio project: **Airline Delay and Cancellation Analysis**.
>
> Flight delays and cancellations cost U.S. airlines billions annually in crew overtime, fuel burn, and passenger rebooking, while severely damaging customer loyalty. Airline operations teams need a single, reconciled source of truth to answer concrete questions: Which carriers and airports drive the most delays? Which routes are chronic bottlenecks? When do cancellations spike during the year, and how do morning delays cascade into evening disruptions?
>
> To solve this, I built a full production-style pipeline using **Python, Oracle SQL, Pytest, and Power BI**, grounded in **100% authentic 2024 federal aviation data**."

---

## [0:45 – 1:30] Dataset & Engineering Scale
> "The dataset comes from the **U.S. Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance** database for **Full Calendar Year 2024**. Across 12 monthly archives, that's **7,079,061 individual scheduled flights**, `109` raw columns, and over **3 GB of uncompressed CSV data**.
>
> Because 7 million rows can easily crash naive notebook workflows, I designed chunked Python pipelines in `src/eda_profiling.py` and `src/data_cleaning.py` that stream 250k–300k rows at a time and export a **191 MB Snappy-compressed Parquet Star Schema** alongside clean dimension CSVs—a 93.7% storage reduction with zero data loss."

---

## [1:30 – 2:35] Python Cleaning & Domain-Aware Edge Cases
> "A major trap in aviation analytics is treating missing values and negative delays blindly. During Phase 2 profiling, I verified **zero duplicates** across all 7.08 million flights, and explicitly handled 8 critical domain edge cases in `src/data_cleaning.py`:
> 1. **Cancelled Flights (`96,315` flights / `1.36%`):** Never imputed arrival delays as zero, and never dropped them—because removing cancelled flights destroys cancellation rate denominators. Interestingly, `3,656` cancelled flights actually had a `DepTime` (gate returns after pushback) while having `NULL` arrival delay.
> 2. **Legitimate Negative Delays (`4.32M` early arrivals down to `-126` min):** Preserved intact in net delay averages, while separating `ARR_DELAY_POS_MIN` and `Delayed-Only (>=15m)` into distinct KPIs.
> 3. **Overnight & `2400` Midnight Clocks (`4,488` occurrences):** Formatted cleanly as `'2400'` strings and normalized to hour `0` (`0..23`) for hourly trend analysis.
> 4. **Diverted Flights (`17,499`):** Separated from completed arrivals because BTS leaves `ArrDelay` null on diversions.
>
> Every rule is enforced by automated `pytest` checks in `tests/test_data_quality.py`."

---

## [2:35 – 3:35] Star Schema & Oracle SQL Warehouse
> "For enterprise analytics, I modeled the data into a 5-table **Star Schema** (`docs/star_schema.png`):
> - Central `FACT_FLIGHTS` at a **1-scheduled-flight-leg grain** (`7.08M` rows)
> - Four conformed dimensions: `DIM_DATE` (`366` days in leap-year 2024), `DIM_AIRLINE` (`15` carriers updated with 2024 DOT names like Envoy Air for `MQ` and PSA Airlines for `OH`), `DIM_AIRPORT` (`348` airports acting as a **role-playing dimension** for both origin and destination), and `DIM_ROUTE` (`6,805` directed airport pairs).
>
> In `sql/`, I authored pure Oracle SQL DDL, PK/FK/CHECK constraints, B-tree indexes, 18 analytical queries using CTEs and `RANK()`/`LAG()` window functions, 5 BI views, and a `python-oracledb` batch loader (`src/database_loader.py`) validated via `--dry-run`."

---

## [3:35 – 4:25] Power BI Dashboard & External Benchmark Verification
> "On the BI layer, `powerbi/` contains the corporate theme, complete DAX measure library—including `USERELATIONSHIP` for role-playing destination airports—and a 5-page dashboard specification covering Executive Overview, Airline Performance, Airport Performance, Route Analysis, and Temporal Trends.
>
> Crucially, I also reconciled our calculations against the **official USDOT Air Travel Consumer Report (ATCR)** in `tests/test_kpi_validation.py`. Aligning our denominator to DOT's scheduled-flight definition, **Hawaiian (`83.56%` vs `83.6%`), Southwest (`79.94%` vs `79.9%`, cancel `0.49%` vs `0.5%`), and JetBlue (`68.34%` vs `68.3%`)** match published federal benchmarks within `0.04` percentage points."

---

## [4:25 – 5:30] Three Major Findings & Business Recommendations
> "Three headline findings stand out from the 2024 data:
> 1. **Carrier & Hub Dispersion:** Across 15 carriers, **Republic Airline (`YX`)** averaged `-1.79` min arrival delay (`85.93%` on-time) and **Delta (`DL`)** achieved `82.74%` on-time (`0.91%` cancelled), whereas **American (`AA`)** averaged `+15.31` min (`73.87%` on-time) and **Frontier (`F9`)** hit `71.26%` on-time with a `2.32%` cancellation rate. Major hubs **MIA (`+14.30m`)**, **DFW (`+13.91m`)**, and **CLT (`+13.90m`)** anchor both origin and destination delay rankings.
> 2. **Chronic Route Bottlenecks (`>= 300` flights):** The worst routes—led by **`JAC-DFW` (`+56.27m`)**, **`EYW-DFW` (`+53.85m`)**, **`DFW-MDT` (`+46.88m`)**, **`ASE-ATL` (`+42.23m`, `6.11%` cancelled)**, and **`SFO-ASE` (`+41.23m`, `4.79%` cancelled)**—pair weather/terrain-sensitive regional spokes with congested mega-hubs.
> 3. **Seasonality & Afternoon Propagation:** Cancellations peaked in **January (`3.73%`)** and **July (`2.90%`, `+18.09m` avg arrival delay)**, while **October–November** were best (`-1.28m` to `-0.32m`). Across the day, early morning flights (`05:00–06:59`) arrive early (`-2.2m`), but **Late-Arriving Aircraft (`40.44%`)** and **Carrier (`34.51%`)** delays cascade to **`+15.47` min** by `20:00`.
>
> **My key recommendations:** Add `10–15` min mid-day turn buffers on high-utilization rotations to break late-aircraft cascades, adjust seasonal block times and minimum connection times on `JAC`/`EYW`/`ASE` hub routes, and shift discretionary maintenance into the September–November low-disruption window."

---

## [5:30 – 6:00] Conclusion
> "Everything in this repository—from chunked Parquet ETL and Oracle SQL to automated pytest verification and documentation—is reproducible and interview-ready. Thank you!"
