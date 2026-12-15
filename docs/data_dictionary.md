# Data Dictionary — U.S. BTS Reporting Carrier On-Time Performance (2024)

This data dictionary documents all fields selected for our analytical pipeline, Star Schema warehouse, KPI calculations, and Power BI dashboard, along with observed 2024 data types, null rates across **7,079,061 raw records**, business meanings, and Phase 3 cleaning requirements.

> **Source Schema:** USDOT Bureau of Transportation Statistics (BTS) *Reporting Carrier On-Time Performance (1987–present)* (`109` usable raw CSV columns per monthly archive; `110` raw CSV header tokens due to BTS's trailing comma).

---

## 1. Selected Core & Star Schema Fields

### A. Calendar & Date Attributes (`DIM_DATE` / `FACT_FLIGHTS`)

| Raw Column Name | Target Star Schema Column | Raw Pandas Type | Target Oracle Type | Observed Nulls (2024) | Business Meaning | Phase 3 Cleaning Requirement |
|---|---|---|---|---:|---|---|
| `FlightDate` | `DIM_DATE.FLIGHT_DATE` / `DATE_KEY` | `str` (`YYYY-MM-DD`) | `DATE` / `NUMBER(8)` | 0 (0.00%) | Scheduled calendar departure date (`2024-01-01` to `2024-12-31`, 366 days) | Parse strictly to `DATE`; derive integer `DATE_KEY` (`YYYYMMDD`) |
| `Year` | `DIM_DATE.YEAR_NUM` | `int64` | `NUMBER(4)` | 0 (0.00%) | Calendar year (`2024`) | Validate `== 2024` |
| `Quarter` | `DIM_DATE.QUARTER_NUM` | `int64` | `NUMBER(1)` | 0 (0.00%) | Calendar quarter (`1`–`4`) | Validate `1..4` |
| `Month` | `DIM_DATE.MONTH_NUM` | `int64` | `NUMBER(2)` | 0 (0.00%) | Calendar month (`1`–`12`) | Validate `1..12`; derive `MONTH_NAME` & `MONTH_ABBR` |
| `DayofMonth` | `DIM_DATE.DAY_OF_MONTH` | `int64` | `NUMBER(2)` | 0 (0.00%) | Day of month (`1`–`31`) | Validate against `FlightDate` |
| `DayOfWeek` | `DIM_DATE.DAY_OF_WEEK` | `int64` | `NUMBER(1)` | 0 (0.00%) | ISO-like day of week (`1` = Monday … `7` = Sunday) | Validate `1..7`; derive `DAY_NAME` & `IS_WEEKEND` |

### B. Carrier & Flight Identifiers (`DIM_AIRLINE` / `FACT_FLIGHTS`)

| Raw Column Name | Target Star Schema Column | Raw Pandas Type | Target Oracle Type | Observed Nulls (2024) | Business Meaning | Phase 3 Cleaning Requirement |
|---|---|---|---|---:|---|---|
| `Reporting_Airline` | `DIM_AIRLINE.AIRLINE_CODE` | `str` | `VARCHAR2(10)` | 0 (0.00%) | Unique BTS carrier code (15 distinct carriers in 2024) | Trim uppercase; join to verified 2024 DOT carrier names |
| `DOT_ID_Reporting_Airline` | `DIM_AIRLINE.DOT_AIRLINE_ID` | `int64` | `NUMBER(10)` | 0 (0.00%) | Immutable numeric DOT entity ID (1:1 with `Reporting_Airline`) | Validate 1:1 mapping; store as attribute in `DIM_AIRLINE` |
| `IATA_CODE_Reporting_Airline` | `DIM_AIRLINE.IATA_CODE` | `str` | `VARCHAR2(10)` | 0 (0.00%) | IATA 2-char carrier code (identical to `Reporting_Airline` in 2024) | Standardize uppercase |
| *(Enriched)* | `DIM_AIRLINE.AIRLINE_NAME` | `str` | `VARCHAR2(100)` | 0 (0.00%) | Official carrier legal/operational name (updated for 2024: `MQ` = Envoy Air, `OH` = PSA Airlines) | Map from verified 2024 DOT lookup table |
| `Flight_Number_Reporting_Airline` | `FACT_FLIGHTS.FLIGHT_NUMBER` | `int64` (has 1 null across year) | `VARCHAR2(10)` | 1 (0.0000%) | Operating carrier flight number | Cast nullable safely (`Int64` / `VARCHAR2`); flag/preserve missing rather than dropping leg |
| `Tail_Number` | `FACT_FLIGHTS.TAIL_NUMBER` | `str` | `VARCHAR2(15)` | 20,152 (0.2847%) | Aircraft FAA registration / tail number | Strip whitespace; preserve `NULL` when unassigned (primarily cancelled flights) |

### C. Airport & Route Attributes (`DIM_AIRPORT` / `DIM_ROUTE`)

| Raw Column Name | Target Star Schema Column | Raw Pandas Type | Target Oracle Type | Observed Nulls (2024) | Business Meaning | Phase 3 Cleaning Requirement |
|---|---|---|---|---:|---|---|
| `OriginAirportID` / `DestAirportID` | `DIM_AIRPORT.DOT_AIRPORT_ID` | `int64` | `NUMBER(10)` | 0 (0.00%) | Immutable DOT numeric airport identifier (348 distinct airports) | Validate 1:1 with IATA code |
| `Origin` / `Dest` | `DIM_AIRPORT.AIRPORT_CODE` | `str` | `VARCHAR2(10)` | 0 (0.00%) | 3-character FAA/IATA airport code (`348` unique origins, `348` unique destinations) | Trim uppercase; enforce role-playing FKs (`ORIGIN_AIRPORT_KEY`, `DEST_AIRPORT_KEY`) |
| `OriginCityName` / `DestCityName` | `DIM_AIRPORT.CITY_NAME` | `str` | `VARCHAR2(100)` | 0 (0.00%) | City/metro market name (e.g., `Atlanta, GA`) | Trim whitespace; verify zero conflicts per `AirportCode` |
| `OriginState` / `DestState` | `DIM_AIRPORT.STATE_CODE` | `str` | `VARCHAR2(5)` | 0 (0.00%) | 2-letter U.S. state/territory postal abbreviation | Standardize uppercase |
| `OriginStateName` / `DestStateName` | `DIM_AIRPORT.STATE_NAME` | `str` | `VARCHAR2(60)` | 0 (0.00%) | Full U.S. state/territory name | Trim whitespace |
| `OriginWac` / `DestWac` | `DIM_AIRPORT.WAC_CODE` | `int64` | `NUMBER(5)` | 0 (0.00%) | DOT World Area Code | Cast integer |
| *(Derived)* `Origin` + `Dest` | `DIM_ROUTE.ROUTE_CODE` | `str` | `VARCHAR2(25)` | 0 (0.00%) | Directed airport-pair `ORIGIN-DEST` (`6,805` unique directed routes) | Construct `ORIGIN || '-' || DEST`; verify constant distance per route |
| `Distance` | `DIM_ROUTE.DISTANCE_MILES` / `FACT_FLIGHTS.DISTANCE_MILES` | `float64` | `NUMBER(8,2)` | 0 (0.00%) | Great-circle airport-pair distance in statute miles (`11` to `5,095` mi) | Validate `> 0`; store in both `DIM_ROUTE` and `FACT_FLIGHTS` |
| `DistanceGroup` | `DIM_ROUTE.DISTANCE_GROUP` | `int64` | `NUMBER(2)` | 0 (0.00%) | BTS 250-mile distance band (`1`–`11`) | Validate `1..11` |

### D. Scheduled & Actual Timings (`FACT_FLIGHTS`)

| Raw Column Name | Target Star Schema Column | Raw Pandas Type | Target Oracle Type | Observed Nulls (2024) | Business Meaning | Phase 3 Cleaning Requirement |
|---|---|---|---|---:|---|---|
| `CRSDepTime` | `CRS_DEP_TIME_HHMM` / `CRS_DEP_HOUR` | `int64` | `VARCHAR2(4)` / `NUMBER(2)` | 0 (0.00%) | Scheduled local departure time (`HHMM`, e.g., `0615`; 1 row = `2400`) | Zero-pad 4-char string; normalize `2400` -> `0000` for hour extraction (`CRS_DEP_HOUR` `0..23`) |
| `DepTime` | `DEP_TIME_HHMM` | `float64` | `VARCHAR2(4)` | 92,659 (1.3089%) | Actual local gate departure time (`HHMM`; `721` rows = `2400`) | Format valid 4-char HHMM; keep `NULL` for unoperated cancelled flights |
| `CRSArrTime` | `CRS_ARR_TIME_HHMM` | `int64` | `VARCHAR2(4)` | 0 (0.00%) | Scheduled local arrival time (`HHMM`) | Zero-pad 4-char string |
| `ArrTime` | `ARR_TIME_HHMM` | `float64` | `VARCHAR2(4)` | 97,854 (1.3823%) | Actual local gate arrival time (`HHMM`; `3,766` rows = `2400`) | Format valid 4-char HHMM; keep `NULL` for cancelled & unreached diverted flights |
| `DepTimeBlk` / `ArrTimeBlk` | `DEP_TIME_BLK` / `ARR_TIME_BLK` | `str` | `VARCHAR2(15)` | 0 (0.00%) | BTS hourly schedule block (e.g., `0600-0659`) | Preserve as clean categorical string |
| `TaxiOut` | `TAXI_OUT_MIN` | `float64` | `NUMBER(6,2)` | 95,734 (1.3524%) | Minutes from gate departure to wheels-off (`1`–`214`) | Preserve `NULL` when not applicable |
| `TaxiIn` | `TAXI_IN_MIN` | `float64` | `NUMBER(6,2)` | 97,856 (1.3823%) | Minutes from wheels-on to gate arrival (`1`–`444`) | Preserve `NULL` when not applicable |
| `CRSElapsedTime` | `CRS_ELAPSED_MIN` | `float64` | `NUMBER(8,2)` | 1 (0.0000%) | Scheduled block time in minutes (`min = -160`, `max = 1,326`) | Flag negative/missing `CRSElapsedTime` anomaly; preserve `NULL` or clean flag |
| `ActualElapsedTime` | `ACTUAL_ELAPSED_MIN` | `float64` | `NUMBER(8,2)` | 113,814 (1.6078%) | Actual block time in minutes (`15`–`792`) | Preserve `NULL` for cancelled & diverted flights |
| `AirTime` | `AIR_TIME_MIN` | `float64` | `NUMBER(8,2)` | 113,814 (1.6078%) | Airborne flight time in minutes (`5`–`723`) | Preserve `NULL` for cancelled & diverted flights |

### E. Delay, Cancellation & Diversion Metrics (`FACT_FLIGHTS`)

| Raw Column Name | Target Star Schema Column | Raw Pandas Type | Target Oracle Type | Observed Nulls (2024) | Business Meaning | Phase 3 Cleaning Requirement |
|---|---|---|---|---:|---|---|
| `DepDelay` | `DEP_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 92,970 (1.3133%) | Actual minus scheduled departure in minutes (`-96` to `+3,777`); negative = early departure | **Preserve negative values**; keep `NULL` when flight did not depart (`92,659` cancelled + `311` cancelled after pushback without valid delay) |
| `DepDelayMinutes` | `DEP_DELAY_POS_MIN` | `float64` | `NUMBER(8,2)` | 92,970 (1.3133%) | `max(DepDelay, 0)` (BTS non-negative departure delay penalty) | Keep distinct from net `DEP_DELAY_MIN` |
| `DepDel15` | `IS_DEP_DELAY_15` | `float64` | `NUMBER(1)` | 92,970 (1.3133%) | `1` if `DepDelay >= 15`, `0` otherwise | Cast nullable `0/1` |
| `ArrDelay` | `ARR_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 113,814 (1.6078%) | Actual minus scheduled arrival in minutes (`-126` to `+3,803`); negative = early arrival | **Preserve negative values**; keep `NULL` for all `96,315` cancelled + `17,499` diverted (`= 113,814`) |
| `ArrDelayMinutes` | `ARR_DELAY_POS_MIN` | `float64` | `NUMBER(8,2)` | 113,814 (1.6078%) | `max(ArrDelay, 0)` (BTS non-negative arrival delay penalty) | Keep distinct from net `ARR_DELAY_MIN` |
| `ArrDel15` | `IS_ARR_DELAY_15` | `float64` | `NUMBER(1)` | 113,814 (1.6078%) | `1` if `ArrDelay >= 15`, `0` otherwise; On-Time = `0` (`ArrDelay < 15`) | Cast nullable `0/1`; compute `IS_ON_TIME` flag |
| `Cancelled` | `IS_CANCELLED` | `float64` | `NUMBER(1)` | 0 (0.00%) | `1` if flight was cancelled (`96,315`), `0` if operated (`6,982,746`) | Cast `NUMBER(1)` `CHECK (IS_CANCELLED IN (0, 1))` |
| `CancellationCode` | `CANCELLATION_CODE` / `CANCELLATION_REASON` | `str` | `VARCHAR2(2)` / `VARCHAR2(30)` | 6,982,746 (98.6394%) | `A` = Carrier (`30,926`), `B` = Weather (`53,605`), `C` = NAS (`11,780`), `D` = Security (`4`) | Map to descriptive label (`Carrier`, `Weather`, `National Airspace System`, `Security`, or `Not Cancelled`) |
| `Diverted` | `IS_DIVERTED` | `float64` | `NUMBER(1)` | 0 (0.00%) | `1` if flight was diverted (`17,499`), `0` otherwise | Cast `NUMBER(1)` `CHECK (IS_DIVERTED IN (0, 1))` |
| *(Derived)* | `FLIGHT_STATUS` | `str` | `VARCHAR2(20)` | 0 (0.00%) | Mutually exclusive operational status: `Completed` (`6,965,247`), `Diverted` (`17,499`), `Cancelled` (`96,315`) | Derive deterministically from `IS_CANCELLED` & `IS_DIVERTED` |
| *(Derived)* | `DELAY_SEVERITY` | `str` | `VARCHAR2(25)` | 0 (0.00%) | `Early (<0)`, `On Time (0-14)`, `Minor (15-44)`, `Moderate (45-119)`, `Severe (120+)`, `Not Applicable` | Derive deterministically from `ARR_DELAY_MIN` & `FLIGHT_STATUS` |
| `CarrierDelay` | `CARRIER_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 5,629,097 (79.5176%) | Delay minutes attributed to air carrier (populated only when `ArrDel15 == 1`: `1,449,964` rows) | Preserve `NULL` when `ArrDelay < 15` or cancelled/diverted |
| `WeatherDelay` | `WEATHER_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 5,629,097 (79.5176%) | Delay minutes attributed to extreme/hazardous weather (`1,449,964` populated) | Preserve `NULL` when not applicable |
| `NASDelay` | `NAS_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 5,629,097 (79.5176%) | Delay minutes attributed to National Airspace System / ATC (`1,449,964` populated) | Preserve `NULL` when not applicable |
| `SecurityDelay` | `SECURITY_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 5,629,097 (79.5176%) | Delay minutes attributed to security breaches/screening (`1,449,964` populated) | Preserve `NULL` when not applicable |
| `LateAircraftDelay` | `LATE_AIRCRAFT_DELAY_MIN` | `float64` | `NUMBER(8,2)` | 5,629,097 (79.5176%) | Delay minutes from late arrival of previous flight using same aircraft (`1,449,964` populated) | Preserve `NULL` when not applicable |

---

## 2. Non-Selected Raw BTS Columns (Retained in Source Archive Only)

The raw BTS files include `45+` additional auxiliary columns not required in the core Star Schema:
- **Redundant Geographic / Group Keys:** `OriginAirportSeqID`, `OriginCityMarketID`, `OriginStateFips`, `DestAirportSeqID`, `DestCityMarketID`, `DestStateFips`, `DepartureDelayGroups`, `ArrivalDelayGroups`, `Flights` (always `1.0`).
- **Tarmac / Wheels Timestamps:** `WheelsOff`, `WheelsOn`, `FirstDepTime`, `TotalAddGTime`, `LongestAddGTime` (populated `~0.72%` for tarmac gate-return events).
- **Multi-Hop Diversion Tracking (`DivAirportLandings`, `DivReachedDest`, `DivActualElapsedTime`, `DivArrDelay`, `DivDistance`, `Div1*`..`Div5*`):** `99.74%`–`100.00%` null across the fleet (populated only for the `17,499` diverted flights; `Div4*` and `Div5*` are `100.00%` null in 2024).

---

## 3. Star Schema Compatibility Verification

Profiling across all **7,079,061** 2024 rows confirmed **100% Star Schema support** with zero structural blockers:
- **`DIM_DATE`:** `366` distinct calendar dates (`2024-01-01` to `2024-12-31`, 2024 leap year), `0` invalid dates.
- **`DIM_AIRLINE`:** `15` distinct `Reporting_Airline` codes with exact 1:1 correspondence to `DOT_ID_Reporting_Airline` and `IATA_CODE_Reporting_Airline`.
- **`DIM_AIRPORT`:** `348` distinct airports identically spanning origins and destinations, with `0` conflicting `AirportID` or `CityName` values per 3-letter airport code. Supports dual role-playing relationships (`ORIGIN_AIRPORT_KEY` and `DEST_AIRPORT_KEY`).
- **`DIM_ROUTE`:** `6,805` distinct directed `Origin-Dest` pairs, with `0` routes exhibiting inconsistent `Distance` values across the year.
