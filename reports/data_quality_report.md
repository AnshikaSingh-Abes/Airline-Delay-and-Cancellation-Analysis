# Data Quality & Validation Report (2024 BTS Flight Operations)

**Pipeline Version:** `src/data_cleaning.py` & `src/data_validation.py`  
**Source Data:** 12 Monthly USDOT/BTS Reporting Carrier On-Time Performance Archives (`2024-01` to `2024-12`)  
**Output Format:** Normalized Star Schema (`data/processed/fact_flights.parquet` + `dim_*.csv`)

---

## 1. Record Count & Schema Summary

| Metric | Value | Notes |
|---|---:|---|
| **Original Raw Row Count** | `7,079,061` | Sum across 12 monthly CSVs inside raw ZIPs |
| **Cleaned Fact Row Count** | `7,079,061` | `100.00%` of scheduled legs retained (including cancelled & diverted) |
| **Exact Duplicate Rows Removed** | `0` | Cross-chunk 64-bit row hash verification across all 49 selected raw columns |
| **Invalid Dates Dropped** | `0` | All `7,079,061` rows strictly inside `2024-01-01` to `2024-12-31` |
| **Invalid HHMM Times Corrected/Nulled** | `0` | All scheduled and actual times conform to `0000`–`2400` with `MM <= 59` |
| **Flagged Minor Schedule Anomalies** | `3` | Preserved with `IS_VALID_SCHEDULE_FLAG = 0` (`1` null FlightNumber, `1` null `CRSElapsedTime`, `1` `CRSElapsedTime = -160`) |
| **Processed Parquet File Size** | `191.28 MB` | Compressed from `3,053.56 MB` raw uncompressed CSV (`93.7%` storage reduction) |

### Star Schema Dimension Integrity

| Table | Row Count | Natural Key Uniqueness | Orphan Fact Foreign Keys |
|---|---:|---:|---:|
| `DIM_DATE` | `366` | `100%` unique (`2024-01-01` to `2024-12-31`, leap year) | `0` |
| `DIM_AIRLINE` | `15` | `100%` unique (`AIRLINE_CODE` & `DOT_AIRLINE_ID`) | `0` |
| `DIM_AIRPORT` | `348` | `100%` unique (`AIRPORT_CODE`, covers both Origin & Dest) | `0` |
| `DIM_ROUTE` | `6,805` | `100%` unique (`ORIGIN_CODE-DEST_CODE`) | `0` |

---

## 2. Missing Value Summary (Cleaned Fact Table)

| Column(s) | Post-Clean Null Count | Post-Clean Null % | Business Justification |
|---|---:|---:|---|
| All Keys (`FLIGHT_KEY`, `DATE_KEY`, `AIRLINE_KEY`, `ORIGIN_AIRPORT_KEY`, `DEST_AIRPORT_KEY`, `ROUTE_KEY`) | `0` | `0.00%` | Surrogate FKs strictly enforced non-null. |
| `IS_CANCELLED`, `IS_DIVERTED`, `FLIGHT_STATUS`, `DELAY_SEVERITY`, `DISTANCE_MILES`, `CRS_DEP_HOUR` | `0` | `0.00%` | Mandatory operational classification & schedule attributes. |
| `FLIGHT_NUMBER` | `1` | `0.00%` | Single raw missing flight number (`2024-08-25`, `F9`) flagged (`IS_VALID_SCHEDULE_FLAG = 0`), leg retained. |
| `TAIL_NUMBER` | `20,152` | `0.28%` | Aircraft registration unassigned on cancelled legs. |
| `DEP_TIME_HHMM` | `92,659` | `1.31%` | Cancelled legs that never left the gate (`96,315 - 3,656`). |
| `DEP_DELAY_MIN`, `DEP_DELAY_POS_MIN`, `IS_DEP_DELAY_15` | `92,970` | `1.31%` | Non-departing cancelled legs (`92,659`) + `311` cancelled gate-returns without delay. |
| `ARR_TIME_HHMM` | `97,854` | `1.38%` | Cancelled legs (`96,315`) + diverted legs that never reached destination (`1,539`). |
| `ARR_DELAY_MIN`, `ARR_DELAY_POS_MIN`, `IS_ARR_DELAY_15`, `IS_ON_TIME`, `ACTUAL_ELAPSED_MIN`, `AIR_TIME_MIN` | `113,814` | `1.61%` | All `96,315` cancelled + all `17,499` diverted legs (`96,315 + 17,499`). **Never imputed as 0.** |
| `CANCELLATION_CODE` | `6,982,746` | `98.64%` | Populated solely on `96,315` cancelled flights; paired with non-null `CANCELLATION_REASON`. |
| Delay Causes (`CARRIER`, `WEATHER`, `NAS`, `SECURITY`, `LATE_AIRCRAFT`) | `5,629,097` | `79.52%` | Populated by BTS exclusively for `1,449,964` flights with `ARR_DELAY_MIN >= 15`. |

---

## 3. Validation of All 8 Special Test Cases

1. **Cancelled Flights with Missing Actual Times (`96,315` rows):**
   - **Rule:** Never drop cancelled flights and never impute `ARR_DELAY_MIN = 0`.
   - **Verified Outcome:** All `96,315` cancelled flights remain in `FACT_FLIGHTS` (`FLIGHT_STATUS = 'Cancelled'`); `3,656` gate-return cancellations retain `DEP_TIME_HHMM`, while `100%` (`96,315`) have `ARR_DELAY_MIN IS NULL`.
2. **Negative Arrival & Departure Delays (`4,318,552` early arrivals; `4,076,900` early departures):**
   - **Rule:** Preserve legitimate early operations (`min ARR_DELAY_MIN = -126m`, `min DEP_DELAY_MIN = -96m`).
   - **Verified Outcome:** Exact `4,318,552` negative arrival delays preserved in `ARR_DELAY_MIN`; separated from non-negative penalty `ARR_DELAY_POS_MIN`.
3. **Overnight Flights & `2400` Timestamps (`238,818` scheduled overnight; `322,041` actual overnight; `4,488` flights with `2400` clock):**
   - **Rule:** Preserve `'2400'` in `*_HHMM` 4-character strings, normalize `'2400' -> 0` for `CRS_DEP_HOUR` (`0..23`), and flag `IS_OVERNIGHT_SCHED` / `IS_OVERNIGHT_ACTUAL`.
   - **Verified Outcome:** `0` out-of-range hours; all `4,488` `2400` clock occurrences flagged cleanly (`HAS_2400_CLOCK = 1`).
4. **Missing Scheduled vs. Actual Time Values:**
   - **Verified Outcome:** `0` missing scheduled times (`CRS_DEP_TIME_HHMM`, `CRS_ARR_TIME_HHMM`); `1,539` operated flights missing `ARR_TIME_HHMM` correspond 1:1 to unreached diversions (`DivReachedDest = 0`).
5. **Duplicate Flight Records:**
   - **Verified Outcome:** `0` exact duplicates removed during cleaning; `FLIGHT_KEY` verified `100%` unique across `7,079,061` rows.
6. **Extreme Delay Values (`110,507` flights with `DEP_DELAY_MIN >= 180` or `ARR_DELAY_MIN >= 180`):**
   - **Rule:** Retain genuine extreme delays (max `3,803m` = `63.38h`) and tag `IS_EXTREME_DELAY = 1` for outlier sensitivity checks.
7. **Invalid Flight Dates, Times & Impossible Numerical Values:**
   - **Verified Outcome:** `0` invalid dates or HHMM times; `3` minor source schedule anomalies (`FlightNum = NULL`, `CRSElapsedTime = NULL`, `CRSElapsedTime = -160`) flagged with `IS_VALID_SCHEDULE_FLAG = 0`.
8. **Diverted Flights (`17,499` rows):**
   - **Verified Outcome:** `0` overlap with `IS_CANCELLED = 1`; all `17,499` classified `FLIGHT_STATUS = 'Diverted'` with `ARR_DELAY_MIN = NULL`.

---

## 4. Remaining Data Quality Limitations

- **Operating vs. Marketing Carrier Granularity:** Raw BTS `Reporting_Airline` identifies the *operating carrier* (including regional partners such as Envoy Air `MQ`, PSA Airlines `OH`, Endeavor Air `9E`, SkyWest `OO`, and Republic `YX`), whereas consumer-facing DOT reports sometimes aggregate mainline + regional partners under a *marketing carrier network*.
- **Diverted Flight Arrival Delay:** BTS leaves `ArrDelay` null for all `17,499` diverted flights (storing diverted completion variance in `DivArrDelay`), so `Avg Arrival Delay` reflects the `6,965,247` non-cancelled, non-diverted completed legs.
- **Unexplained Delay Cause Minutes Under 15 Minutes:** Per 14 CFR Part 234, carriers report `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, and `LateAircraftDelay` only when `ArrDelay >= 15` (`1,449,964` flights). Minor delays (`1–14` min) have no cause breakdown.
