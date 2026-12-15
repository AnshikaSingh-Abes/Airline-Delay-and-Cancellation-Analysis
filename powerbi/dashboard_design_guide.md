# Power BI Dashboard Design & Assembly Guide

**File Status:** Power BI Desktop (`PBIDesktop.exe`) is **not installed** in this Windows environment, so no `.pbix` binary was generated (per project policy: never fabricate an invalid `.pbix`). Instead, this directory provides the complete import-ready Star Schema files (`data/processed/`), corporate theme (`powerbi/theme.json`), verified DAX measure library (`powerbi/dax_measures.md`), and the 5-page dashboard specification below.

---

## 1. Data Ingestion & Model Configuration in Power BI Desktop

1. **Apply Theme:** *View -> Themes -> Browse for themes* -> select `powerbi/theme.json`.
2. **Load Star Schema Tables** from `data/processed/`:
   - `dim_date.csv` -> `DIM_DATE`
   - `dim_airline.csv` -> `DIM_AIRLINE`
   - `dim_airport.csv` -> `DIM_AIRPORT`
   - `dim_route.csv` -> `DIM_ROUTE`
   - `fact_flights.parquet` -> `FACT_FLIGHTS` (via *Get Data -> More -> Parquet*, or connect directly to Oracle Database views/tables in `sql/06_create_views.sql`).
3. **Configure Relationships (Model View):**
   - `DIM_DATE[DATE_KEY]` (1) -> (*) `FACT_FLIGHTS[DATE_KEY]` (Active)
   - `DIM_AIRLINE[AIRLINE_KEY]` (1) -> (*) `FACT_FLIGHTS[AIRLINE_KEY]` (Active)
   - `DIM_AIRPORT[AIRPORT_KEY]` (1) -> (*) `FACT_FLIGHTS[ORIGIN_AIRPORT_KEY]` (Active)
   - `DIM_AIRPORT[AIRPORT_KEY]` (1) -> (*) `FACT_FLIGHTS[DEST_AIRPORT_KEY]` (Inactive — activated by `USERELATIONSHIP` in `Dest *` measures)
   - `DIM_ROUTE[ROUTE_KEY]` (1) -> (*) `FACT_FLIGHTS[ROUTE_KEY]` (Active)
4. **Create Disconnected Parameter Table (Optional Route Threshold Slicer):**
   - *Modeling -> New Parameter -> Numeric Range*: `Route Threshold` (`100` to `1000`, step `100`, default `300`).
5. **Create `_Measures` Table:** Paste all measures from `powerbi/dax_measures.md` and format percentages as `0.00"%"`, minutes as `0.00" min"`, and counts as `#,##0`.

---

## 2. Shared Navigation, Global Slicers & Interactivity

Every page includes a consistent **left navigation rail / top banner** with:
- **Page Navigation Buttons:** *1. Executive Overview*, *2. Airline Performance*, *3. Airport Performance*, *4. Route Analysis*, *5. Time-Based Analysis*.
- **Global Slicer Panel:**
  - `DIM_DATE[MONTH_NAME]` (dropdown / tile)
  - `DIM_AIRLINE[AIRLINE_NAME]` (search dropdown)
  - `DIM_AIRPORT[STATE_CODE]` & `DIM_AIRPORT[AIRPORT_CODE]` (Origin)
  - `DIM_ROUTE[ROUTE_CODE]` (search dropdown)
  - `FACT_FLIGHTS[FLIGHT_STATUS]` (`Completed`, `Cancelled`, `Diverted`)
- **Cross-Filtering & Tooltips:** Enable cross-filtering on all visuals; configure a dedicated **Tooltip Page** showing `Total Scheduled Flights`, `Cancellation Rate (%)`, `Avg Arrival Delay (min)`, `Avg Delay (Delayed Only)`, and `On-Time Rate (%)`.

---

## 3. Page-by-Page Visual Specifications

### Page 1: Executive Overview
- **Top KPI Card Row (7 Cards):** `Total Scheduled Flights`, `Total Operated Flights`, `Total Cancelled Flights`, `Cancellation Rate (%)`, `Avg Arrival Delay (min)`, `Avg Departure Delay (min)`, `On-Time Rate (%)`.
- **Visual 1 (Combo Line & Clustered Column):** Monthly Flight Volume (`Total Scheduled Flights`) vs. `Cancellation Rate (%)` (`DIM_DATE[MONTH_ABBR]`).
- **Visual 2 (Line Chart):** Monthly `Avg Arrival Delay (min)` & `Avg Departure Delay (min)` with `0`-minute horizontal reference line.
- **Visual 3 (Clustered Bar Chart):** `Avg Arrival Delay (min)` by `DIM_AIRLINE[AIRLINE_NAME]` using conditional color `[Delay Direction Color]` (teal for negative/early, navy for `<10m`, crimson for `>=10m`).
- **Visual 4 (Donut / Stacked Bar):** `Total Scheduled Flights` by `FACT_FLIGHTS[FLIGHT_STATUS]` (`Completed`, `Cancelled`, `Diverted`).

### Page 2: Airline Performance
- **KPI Strip:** Best Airline (`YX` / lowest avg arrival delay), Highest Cancellation Airline, Network On-Time Rate.
- **Visual 1 (Clustered Bar):** `Avg Arrival Delay (min)` vs. `Avg Departure Delay (min)` by `DIM_AIRLINE[AIRLINE_NAME]`.
- **Visual 2 (Bar Chart):** `Cancellation Rate (%)` by `DIM_AIRLINE[AIRLINE_NAME]`.
- **Visual 3 (Bar Chart):** `On-Time Rate (%)` by `DIM_AIRLINE[AIRLINE_NAME]` with target reference line (`80%`).
- **Visual 4 (Matrix / Ranking Table):** `Airline Avg Arrival Delay Rank`, `AIRLINE_NAME`, `CARRIER_GROUP`, `Total Scheduled Flights`, `Cancellation Rate (%)`, `Avg Arrival Delay (min)`, `Avg Arrival Delay - Delayed Flights Only (min)`, `On-Time Rate (%)`.

### Page 3: Airport Performance
- **Slicer/Toggle:** Minimum Airport Volume filter (`>= 10,000` scheduled flights) to exclude tiny regional airstrips.
- **Visual 1 (Bar Chart):** Top 15 Origin Airports by `Avg Arrival Delay (min)`.
- **Visual 2 (Scatter Plot):** Origin vs. Destination comparison (`Avg Arrival Delay (min)` on X-axis vs. `Dest Avg Arrival Delay (min)` on Y-axis, bubble size = `Total Scheduled Flights`, detail = `DIM_AIRPORT[AIRPORT_CODE]`).
- **Visual 3 (Bar Chart):** Top 15 Origin Airports by `Cancellation Rate (%)`.
- **Visual 4 (Ranking Table):** `AIRPORT_CODE`, `CITY_NAME`, `STATE_CODE`, `Total Scheduled Flights`, `Cancellation Rate (%)`, `Avg Departure Delay (min)`, `Dest Avg Arrival Delay (min)`, `Dest On-Time Rate (%)`.

### Page 4: Route Analysis
- **Slicer:** `Route Threshold` (`Min Route Flight Threshold`, default `300` completed flights).
- **Visual 1 (Highlight Card / Bar Chart):** **Top 5 Worst-Performing Routes** ranked by `Route Avg Arrival Delay (Qualified)` descending (Top N filter = Top 5).
- **Visual 2 (Scatter Chart):** `Avg Arrival Delay (min)` vs. `Cancellation Rate (%)` across qualified routes (size = `Total Completed Flights`).
- **Visual 3 (Bar Chart):** Highest-volume routes (`Total Scheduled Flights`) and their `On-Time Rate (%)`.
- **Visual 4 (Drill-Down Matrix):** Hierarchy `DIM_ROUTE[ORIGIN_CODE]` -> `DIM_ROUTE[DEST_CODE]` -> `DIM_AIRLINE[AIRLINE_NAME]` showing `Total Completed Flights`, `Avg Arrival Delay (min)`, `Cancellation Rate (%)`, and `On-Time Rate (%)`.

### Page 5: Time-Based Analysis
- **Visual 1 (Line/Column Chart):** Monthly `Avg Arrival Delay (min)` & `Cancellation Rate (%)` across `DIM_DATE[MONTH_ABBR]`.
- **Visual 2 (Clustered Column):** Day-of-Week (`DIM_DATE[DAY_NAME]`, sorted by `DAY_OF_WEEK`) `Avg Arrival Delay (min)` and `On-Time Rate (%)`.
- **Visual 3 (Line Chart):** Scheduled Departure Hour (`FACT_FLIGHTS[CRS_DEP_HOUR]`, `0..23`) vs. `Avg Arrival Delay (min)` & `Avg Departure Delay (min)` demonstrating afternoon/evening delay cascade.
- **Visual 4 (Matrix Heatmap):** `DAY_NAME` (rows) x `CRS_DEP_HOUR` (columns) colored by `Avg Arrival Delay (min)`.
- **Visual 5 (Stacked Bar):** `DELAY_SEVERITY` distribution across months/quarters.
