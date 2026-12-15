# 3-Minute Project Demonstration Script & Interview Q&A

---

## Part 1: 3-Minute Project Demonstration Script
**Target Duration:** ~3 minutes (`~420` words at a steady, confident speaking pace)

### [0:00 – 0:30] Problem & Scope
> "Hi, I'm presenting my end-to-end analytics project: **Airline Delay and Cancellation Analysis**.
>
> Flight delays and cancellations cost airlines billions in crew overtime, fuel burn, and rebooking while eroding customer trust. To diagnose carrier, airport, route, and time-of-day bottlenecks, I analyzed the complete **2024 U.S. Bureau of Transportation Statistics On-Time Performance** dataset—**7,079,061 scheduled domestic flights** across **15 carriers**, **348 airports**, and **6,805 routes**, totaling **3.05 GB** of raw CSV data."

### [0:30 – 1:15] Chunked Python ETL & Domain Edge Cases
> "Loading 7 million rows naively in memory doesn't scale, so I built chunked streaming pipelines in `src/eda_profiling.py` and `src/data_cleaning.py` that process 250k–300k rows at a time and export a **191 MB Snappy Parquet Star Schema**—a 93.7% storage reduction with zero data loss.
>
> More importantly, I preserved aviation domain edge cases instead of blindly dropping or imputing nulls:
> - **96,315 cancelled flights** and **17,499 diverted flights** are retained with `ARR_DELAY_MIN = NULL` so cancellation denominators stay exact.
> - **4.32 million early arrivals** (negative delays down to `-126` min) are preserved in net averages (`+7.10` min), separate from delayed-only severity (`+71.58` min for `>=15m`).
> - **4,488 `2400` midnight clocks** and **238k+ scheduled overnight flights** are preserved as `'2400'` strings and mapped to hour `0` (`0..23`).
> Every rule is enforced by automated `pytest` checks."

### [1:15 – 2:00] Star Schema, Oracle SQL & Benchmark Validation
> "I modeled the data into a 5-table **Star Schema** (`FACT_FLIGHTS` at one-scheduled-leg grain, joined to `DIM_DATE`, `DIM_AIRLINE`, role-playing `DIM_AIRPORT`, and `DIM_ROUTE`) with Oracle DDL, constraints, B-tree indexes, analytical window queries, 5 BI views, and a `python-oracledb` batch loader verified via `--dry-run`.
>
> I also verified our numbers against the official **USDOT Air Travel Consumer Report** for December 2024: once aligned to DOT's scheduled denominator, **Hawaiian (`83.56%` vs `83.6%`), Southwest (`79.94%` vs `79.9%`), and JetBlue (`68.34%` vs `68.3%`)** match federal benchmarks within `0.04` percentage points."

### [2:00 – 2:40] Key Analytical Insights & Recommendations
> "Three findings stand out:
> 1. **Carrier & Hub Dispersion:** **Republic (`-1.79m`)** and **Delta (`+3.66m`, `0.91%` cancelled)** led reliability, while **American (`+15.31m`)** and **Frontier (`+15.25m`, `2.32%` cancelled)** trailed. Hubs **MIA (`+14.30m`)**, **DFW (`+13.91m`)**, and **CLT (`+13.90m`)** anchored network delays.
> 2. **Route Bottlenecks (`>=300` flights):** `JAC-DFW` (`+56.27m`), `EYW-DFW` (`+53.85m`), and `ASE-ATL` (`+42.23m`, `6.11%` cancelled) suffered 6–8x the national average delay.
> 3. **Afternoon Delay Cascade:** Flights departing at `05:00` average `-2.24m`, escalating to **`+15.47m`** by `20:00`, driven **40.44%** by late-arriving aircraft and **34.51%** by carrier delays."

### [2:40 – 3:00] Actionable Impact & Closing
> "Based on this evidence, I recommended mid-day turn buffers (`10–15` min) on high-utilization rotations, revised seasonal block times on mountain/island hub spokes (`JAC`, `EYW`, `ASE`), and shifting discretionary maintenance into the low-disruption September–November window. The codebase, Oracle SQL, Power BI DAX/spec, and `pytest` suite are fully documented and reproducible. Thank you!"

---

## Part 2: Edge-Case Deep-Dive Quick Reference

| Edge Case | 2024 Count | Handling Rule in Pipeline | Why It Matters |
|---|---:|---|---|
| **Cancelled Flights** | `96,315` (`1.36%`) | Retained in `FACT_FLIGHTS` (`FLIGHT_STATUS = 'Cancelled'`); `ARR_DELAY_MIN = NULL` (even for `3,656` gate-return cancellations with `DepTime`). | Dropping cancelled rows corrupts cancellation rates; imputing `0` falsely inflates on-time performance. |
| **Diverted Flights** | `17,499` (`0.25%` op.) | Mutually exclusive (`IS_DIVERTED = 1`, `IS_CANCELLED = 0`); `ARR_DELAY_MIN = NULL` per BTS schema (`1,539` never reached destination). | Prevents distorting completed-flight arrival averages while keeping diversion volume measurable. |
| **Negative Delays** | `4,318,552` arr / `4,076,900` dep | Preserved in `ARR_DELAY_MIN` (down to `-126m`) and `DEP_DELAY_MIN` (`-96m`); separated from `ARR_DELAY_POS_MIN` and `Delayed-Only (>=15m)`. | Clamping negatives to `0` overstates expected net travel time; mixing with delayed-only hides true recovery severity (`+71.58m`). |
| **Overnight Flights** | `238,818` sched / `322,041` actual | Flagged via `IS_OVERNIGHT_SCHED` and `IS_OVERNIGHT_ACTUAL` when arrival `HHMM <` departure `HHMM`; raw `ArrDelay` / `ActualElapsedTime` trusted. | Naive `ArrTime - DepTime` subtraction produces false `-1400`-minute durations on red-eye flights. |
| **`2400` Timestamps** | `4,488` flights | Preserved as `'2400'` in 4-char `*_HHMM` strings (`CRSDepTime=1`, `DepTime=721`, `CRSArrTime=0`, `ArrTime=3766`); mapped `24 -> 0` for `CRS_DEP_HOUR`. | Standard datetime parsers crash on `24:00`; keeping `0..23` prevents a phantom 25th hour bucket in hourly charts. |

---

## Part 3: 10 Likely Interview Questions & Model Answers

1. **Why did you keep cancelled flights instead of dropping rows with missing `ArrDelay`?**  
   Dropping rows with null `ArrDelay` deletes all `96,315` cancelled flights and `17,499` diverted flights, making it impossible to compute the `1.36%` cancellation rate (`Cancelled / Total Scheduled`). Instead, I retained them with `ARR_DELAY_MIN = NULL` and controlled denominators explicitly via `FLIGHT_STATUS` and `COUNT(ARR_DELAY_MIN)`.

2. **How did you process 7.08 million rows (~3.05 GB CSV) without running out of memory?**  
   Both `src/eda_profiling.py` and `src/data_cleaning.py` stream CSVs directly inside the raw `.zip` archives using `pandas.read_csv(..., chunksize=250_000/300_000)` with column pruning (`usecols`), streaming Welford variance (`RunningStats`), and incremental `pyarrow.parquet.ParquetWriter` output—compressing `3.05 GB` down to `191.28 MB` Snappy Parquet.

3. **Why did you preserve negative delays instead of using `ArrDelayMinutes` everywhere?**  
   In 2024, `62.00%` (`4,318,552`) of completed flights arrived early (`ArrDelay < 0`, median `-6.0` min). Preserving negatives gives the true net arrival expectation (`+7.10` min), whereas `ARR_DELAY_POS_MIN` (`+15.90` min) measures pure lateness penalty and `>=15m` delayed-only (`+71.58` min) measures disruption severity when delayed. Separating all three avoids misleading stakeholders.

4. **How did you handle `2400` timestamps and overnight red-eye flights?**  
   In `src/data_validation.py`, `format_hhmm_series()` validates `0000`–`2400` (`MM <= 59`, disallowing `2401+`) and keeps `'2400'` intact in 4-character strings (`4,488` rows). `extract_dep_hour()` normalizes hour `24` to `0` so `CRS_DEP_HOUR` stays strictly `0..23`, while `IS_OVERNIGHT_SCHED` (`238,818`) and `IS_OVERNIGHT_ACTUAL` (`322,041`) flag midnight-crossing legs.

5. **Why is `DIM_AIRPORT` modeled as a role-playing dimension in your Star Schema?**  
   Every flight has both an origin and a destination airport sharing identical attributes (`AIRPORT_CODE`, `CITY_NAME`, `STATE_CODE`, `WAC_CODE`). Modeling one conformed `DIM_AIRPORT` (`348` rows) linked via `ORIGIN_AIRPORT_KEY` (active) and `DEST_AIRPORT_KEY` (SQL alias or Power BI `USERELATIONSHIP()`) eliminates duplicate airport maintenance and guarantees consistent geographic filtering.

6. **How did you ensure KPI consistency across Python, Oracle SQL, and Power BI DAX?**  
   I documented exact numerators, denominators, and filter predicates in `docs/kpi_definitions.md`, implemented identical logic in `src/kpi_analysis.py`, `sql/05_business_analysis_queries.sql`, `sql/06_create_views.sql`, and `powerbi/dax_measures.md`, and verified parity via `tests/test_kpi_validation.py` across all 15 carriers and 12 months.

7. **Why did your December 2024 on-time rate differ slightly from USDOT's published ATCR headline before denominator alignment?**  
   Our core A14 KPI divides on-time flights by *completed* flights with valid arrival delay (`79.18%` full year), whereas DOT's ATCR counts cancelled and diverted flights as "not on time" in the *scheduled* denominator (`77.91%`). Aligning denominators and comparing single-brand operating carriers (`HA`, `WN`, `B6`) reconciled within `0.04` percentage points (`83.56%` vs `83.6%`, `79.94%` vs `79.9%`, `68.34%` vs `68.3%`).

8. **Why did you apply a minimum threshold (`>= 300` completed flights) when ranking worst routes?**  
   Without a volume floor, one-off charters or seasonal diversion legs with 1–5 flights can dominate worst-route averages. Setting a configurable `>= 300` completed-flight threshold (~6 flights/week) surfaces chronic operational bottlenecks like `JAC-DFW` (`+56.27m`, `n=608`) and `EYW-DFW` (`+53.85m`, `n=518`), with sensitivity verified at `100` and `500` flights.

9. **What caused the afternoon delay spike from `-2.24` min at `05:00` to `+15.47` min at `20:00`, and what do you recommend?**  
   BTS delay-cause data across `1,449,964` delayed flights shows **Late-Arriving Aircraft (`40.44%`)** and **Carrier (`34.51%`)** account for `74.95%` of delay minutes—meaning morning delays propagate across downstream tail rotations. I recommend adding `10–15` min mid-day "firebreak" turn buffers (`12:00–15:00`), staging reserve crews at `DFW`/`CLT`/`MIA`, and tuning seasonal block times on `JAC`/`EYW`/`ASE` routes.

10. **What data-quality anomalies did you discover in raw BTS 2024 data, and how did you handle them?**  
    Cross-chunk hashing found `0` exact duplicates and `0` invalid dates, while uncovering `3` minor source schedule anomalies (`1` null flight number on `2024-08-25` `F9`, `1` null `CRSElapsedTime`, and `1` `CRSElapsedTime = -160`) plus legacy carrier-code reuse (`MQ`/`OH`). I flagged the `3` anomalies with `IS_VALID_SCHEDULE_FLAG = 0` without dropping flights and enriched `DIM_AIRLINE` with verified 2024 DOT names (`Envoy Air`, `PSA Airlines Inc.`).
