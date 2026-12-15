# Phase 2: Exploratory Data Analysis & Data Profiling Summary (2024 BTS Data)

**Dataset:** USDOT Bureau of Transportation Statistics (BTS) *Reporting Carrier On-Time Performance*  
**Reporting Period:** Calendar Year 2024 (`2024-01-01` to `2024-12-31`, 366 days — leap year)  
**Profiling Scope:** All **12 monthly ZIP archives** processed in 250,000-row chunks (**7,079,061 total records**, **109 usable columns**)  
**Profiling Script:** [src/eda_profiling.py](../src/eda_profiling.py)  
**Machine-Readable Output:** [reports/eda_profile_2024.json](eda_profile_2024.json)

---

## 1. Structural & Schema Verification

- **Total Records:** `7,079,061` scheduled flight legs across `12` monthly CSV files inside `data/raw/`.
- **Columns:** `109` usable columns (`110` raw CSV header tokens due to BTS's trailing comma at line endings).
- **Duplicates:**
  - Exact full-row duplicates across all 109 columns: **`0`**
  - Natural flight-key duplicates on `(FlightDate, Reporting_Airline, Flight_Number_Reporting_Airline, Origin, Dest, CRSDepTime)`: **`0`**
- **Star Schema Feasibility (`100%` Verified):**
  - **Airlines (`DIM_AIRLINE`):** `15` distinct reporting carriers (`9E`, `AA`, `AS`, `B6`, `DL`, `F9`, `G4`, `HA`, `MQ`, `NK`, `OH`, `OO`, `UA`, `WN`, `YX`), with exact `1:1` correspondence between `Reporting_Airline`, `DOT_ID_Reporting_Airline`, and `IATA_CODE_Reporting_Airline`.
  - **Airports (`DIM_AIRPORT`):** `348` distinct airports identically spanning origin and destination roles, with `0` conflicting `AirportID` or `CityName` mappings per 3-letter IATA code.
  - **Routes (`DIM_ROUTE`):** `6,805` distinct directed `Origin-Dest` routes, with `0` routes exhibiting inconsistent `Distance` values across 2024.
  - **Dates (`DIM_DATE`):** `366` valid dates (`2024-01-01` to `2024-12-31`), `0` invalid dates.

### Official Airline Code-to-Name Mapping Finding
Downloading the legacy `L_UNIQUE_CARRIERS.csv` lookup table revealed historical code reuse: legacy tables map `MQ` to *American Eagle Airlines Inc.* and `OH` to *Comair Inc.*, whereas in **2024 DOT/BTS reporting** `MQ` (`20398`) is **Envoy Air** and `OH` (`20397`) is **PSA Airlines Inc.** We documented both `L_UNIQUE_CARRIERS.csv` and the verified 2024 lookup [airline_lookup_2024.csv](../data/raw/airline_lookup_2024.csv) so `DIM_AIRLINE` reflects accurate 2024 carrier identities.

---

## 2. Missing Value Profile & Business-Aware Explanations

| Column Group | Null Count | Null % | Root Cause / Business Explanation |
|---|---:|---:|---|
| Core schedule & geography (`FlightDate`, `Reporting_Airline`, `Origin`, `Dest`, `CRSDepTime`, `CRSArrTime`, `Distance`, `Cancelled`, `Diverted`) | `0` | `0.00%` | Mandatory schedule fields are 100% populated. |
| `Tail_Number` | `20,152` | `0.28%` | Aircraft registration frequently unassigned on cancelled legs. |
| `DepTime` | `92,659` | `1.31%` | Missing strictly on unoperated cancelled flights (`96,315 - 3,656 = 92,659`). |
| `DepDelay`, `DepDelayMinutes`, `DepDel15` | `92,970` | `1.31%` | Missing on `92,659` non-departing cancelled flights plus `311` cancelled gate-returns. |
| `ArrTime` | `97,854` | `1.38%` | Missing on `96,315` cancelled flights + `1,539` diverted flights that did not reach destination (`96,315 + 1,539 = 97,854`). |
| `ArrDelay`, `ArrDelayMinutes`, `ArrDel15`, `ActualElapsedTime`, `AirTime` | `113,814` | `1.61%` | Missing on all `96,315` cancelled flights + all `17,499` diverted flights (`96,315 + 17,499 = 113,814`). |
| `CancellationCode` | `6,982,746` | `98.64%` | Populated exclusively on the `96,315` cancelled flights (`0` missing among cancelled). |
| Delay Causes (`CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay`) | `5,629,097` | `79.52%` | Populated exclusively when `ArrDel15 == 1` (`1,449,964` flights arriving `>= 15` min late). |
| `Flight_Number_Reporting_Airline` | `1` | `0.00%` | Single anomalous row (`2024-08-25`, `F9`). |
| `CRSElapsedTime` | `1` | `0.00%` | Single anomalous row (`2024-02-11`, `NK`, also `DivAirportLandings = 9.0`). |
| `DivAirportLandings` | `2` | `0.00%` | Two anomalous rows (`2024-07-10` and `2024-07-15`, `F9`). |

---

## 3. Numerical Distributions (Raw 2024 Fleet)

| Metric | Valid Count | Min | P05 | P25 | Median (P50) | Mean | P75 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `DepDelay` (min) | 6,986,091 | -96 | -10 | -6 | -2 | 12.68 | 9 | 84 | 216 | 3,777 |
| `ArrDelay` (min) | 6,965,247 | -126 | -27 | -15 | -6 | 7.10 | 9 | 83 | 215 | 3,803 |
| `CRSElapsedTime` (min) | 7,079,060 | -160 | 65 | 93 | 130 | 146.77 | 177 | 305 | 375 | 1,326 |
| `ActualElapsedTime` (min) | 6,965,247 | 15 | 59 | 88 | 125 | 141.22 | 172 | 297 | 368 | 792 |
| `AirTime` (min) | 6,965,247 | 5 | 36 | 63 | 98 | 115.00 | 145 | 269 | 335 | 723 |
| `Distance` (miles) | 7,079,061 | 11 | 177 | 399 | 680 | 833.91 | 1,069 | 2,174 | 2,611 | 5,095 |
| `TaxiOut` (min) | 6,983,327 | 1 | 9 | 12 | 15 | 17.90 | 21 | 35 | 55 | 214 |
| `TaxiIn` (min) | 6,981,205 | 1 | 3 | 5 | 6 | 8.33 | 10 | 20 | 35 | 444 |

**Key Skewness Insight:** Median `ArrDelay` is **`-6.0` minutes** (flights typically arrive early), whereas mean `ArrDelay` is **`+7.10` minutes** (`std = 57.99` min) due to the heavy right tail of severe delays.

---

## 4. Investigation of All 8 Special Edge Cases

1. **Cancelled Flights with Missing Actual Times (`96,315` flights / `1.3606%`):**
   - `92,659` are missing both `DepTime` and `ArrTime`.
   - `3,656` cancelled flights actually have a recorded `DepTime` (`3,345` also have `DepDelay`) — reflecting gate returns / cancellations after pushback — while `0` have `ArrTime` or `ArrDelay`.
   - Breakdown by `CancellationCode`: Weather (`B`) = `53,605` (`55.66%`), Carrier (`A`) = `30,926` (`32.11%`), NAS (`C`) = `11,780` (`12.23%`), Security (`D`) = `4` (`0.004%`).
2. **Negative Delays (Early Operations):**
   - `4,076,020` operated flights (`58.37%` of operated) departed early (`DepDelay < 0`, down to `-96` min).
   - `4,318,552` operated flights (`62.00%` of completed arrivals) arrived early (`ArrDelay < 0`, down to `-126` min).
   - **Rule:** Legitimate negative delays must be preserved intact in net mean delay calculations.
3. **Overnight Flights & `2400` Midnight Clocks:**
   - `2400` encoding appears in `CRSDepTime` (`1` row: `HA` on `2024-03-08`), `DepTime` (`721` rows), and `ArrTime` (`3,766` rows); `0000` appears `0` times.
   - Overnight schedules (`CRSArrTime < CRSDepTime`): `238,818` flights; overnight actual operated flights (`ArrTime < DepTime`): `322,041` flights.
4. **Missing Scheduled/Actual Times:**
   - `CRSDepTime` and `CRSArrTime` have `0` nulls.
   - Among `6,982,746` non-cancelled (operated) flights, `0` are missing `DepTime` or `DepDelay`, while `1,539` are missing `ArrTime` (all diverted) and `17,499` are missing `ArrDelay` (all diverted).
5. **Duplicate Flight Records:**
   - `0` exact full-row duplicates and `0` natural-key duplicates across all `7,079,061` rows.
6. **Extreme Delays:**
   - `100,586` flights arrived `>= 180` min (3+ hrs) late; `23,657` arrived `>= 360` min (6+ hrs) late; `7,571` arrived `>= 720` min (12+ hrs) late; `568` arrived `>= 1,440` min (24+ hrs) late.
   - Maximum recorded `ArrDelay`: **`3,803` minutes** (`63.38` hours) on `AA 964` (`AUS -> MIA`, `2024-07-05`, `DepDelay = 3,777` min).
7. **Invalid Dates, Times, & Impossible Values:**
   - `0` invalid `FlightDate` rows and `0` invalid HHMM time formats (`MM > 59` or `> 2400`).
   - `0` non-positive `Distance`, `AirTime`, or `ActualElapsedTime` values.
   - `1` row with negative `CRSElapsedTime = -160.0` (`WN`, `2024-03-27`) and `1` row with `CRSElapsedTime = NaN` (`NK`, `2024-02-11`).
8. **Diverted Flights (`17,499` flights / `0.2472%`):**
   - `0` overlap with `Cancelled == 1`.
   - `15,960` reached destination (`DivReachedDest = 1`) and have `ArrTime`, while `1,539` never reached scheduled destination (`DivReachedDest = 0`, `ArrTime = NULL`).
   - **All `17,499` diverted flights have `ArrDelay = NULL`** in BTS reporting (BTS places diversion arrival variance in `DivArrDelay`), which explains why `completed_with_arr_delay` = `6,965,247` (`6,982,746 - 17,499`).

---

## 5. Preliminary Operational Findings (To Be Formalized in Phases 7 & 9)

- **Monthly Seasonality:** Cancellation rates peaked in **January (`3.73%`)** and **July (`2.90%`)**, while **November (`0.46%`)** and **February (`0.58%`)** had the lowest cancellations. Average arrival delay peaked in **July (`+18.09` min)** and **May (`+14.05` min)**, while **October (`-1.28` min)** and **November (`-0.32` min)** averaged early arrivals!
- **Carrier Variation:** Among all 15 carriers, **Republic Airline (`YX`)** posted the lowest average arrival delay (`-1.79` min, `85.93%` on-time) and **Hawaiian (`HA`)** posted `84.55%` on-time (`+4.25` min), whereas **American (`AA`)** (`+15.31` min, `73.87%` on-time) and **Frontier (`F9`)** (`+15.25` min, `71.26%` on-time, `2.32%` cancelled) recorded the highest average arrival delays.
- **Time-of-Day Propagation:** Early morning departures (`05:00`–`07:59`) average **early arrivals (`-2.24` to `-0.42` min)**, then average arrival delay climbs monotonically throughout the day to **`+15.47` min** for `20:00`–`20:59` departures as late-aircraft delays cascade.

---

## 6. Visualizations Created
- [eda_01_missingness_and_cancellations.png](figures/eda_01_missingness_and_cancellations.png)
- [eda_02_monthly_trends.png](figures/eda_02_monthly_trends.png)
- [eda_03_airline_comparison.png](figures/eda_03_airline_comparison.png)
- [eda_04_temporal_patterns.png](figures/eda_04_temporal_patterns.png)
- [eda_05_delay_quantiles_and_causes.png](figures/eda_05_delay_quantiles_and_causes.png)
