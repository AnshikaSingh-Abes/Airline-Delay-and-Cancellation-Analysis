# Power BI Implementation Checklist (5-Page Interactive Dashboard)

**Status:** Ready for assembly in Microsoft Power BI Desktop (`PBIDesktop.exe` is not installed on this build host, so no `.pbix` binary was created).

---

## Step 1: Verify Import-Ready Star Schema Files
Confirm all 5 files exist in `data/processed/`:
- [ ] `dim_date.csv` (`366` rows)
- [ ] `dim_airline.csv` (`15` rows)
- [ ] `dim_airport.csv` (`348` rows)
- [ ] `dim_route.csv` (`6,805` rows)
- [ ] `fact_flights.parquet` (`7,079,061` rows, `191.28 MB`) *(or connect to Oracle views in `sql/06_create_views.sql`)*

---

## Step 2: Load Data & Apply Theme
- [ ] Open **Power BI Desktop** -> *View -> Themes -> Browse for themes* -> select `powerbi/theme.json`.
- [ ] Load `dim_date.csv`, `dim_airline.csv`, `dim_airport.csv`, `dim_route.csv` (*Get Data -> Text/CSV*, promote headers).
- [ ] Load `fact_flights.parquet` (*Get Data -> More -> Parquet*).

---

## Step 3: Configure Star Schema Relationships (Model View)
- [ ] `DIM_DATE[DATE_KEY]` (`1`) -> (`*`) `FACT_FLIGHTS[DATE_KEY]` (**Active**)
- [ ] `DIM_AIRLINE[AIRLINE_KEY]` (`1`) -> (`*`) `FACT_FLIGHTS[AIRLINE_KEY]` (**Active**)
- [ ] `DIM_AIRPORT[AIRPORT_KEY]` (`1`) -> (`*`) `FACT_FLIGHTS[ORIGIN_AIRPORT_KEY]` (**Active**)
- [ ] `DIM_AIRPORT[AIRPORT_KEY]` (`1`) -> (`*`) `FACT_FLIGHTS[DEST_AIRPORT_KEY]` (**Inactive** — used by `USERELATIONSHIP` in `Dest *` measures)
- [ ] `DIM_ROUTE[ROUTE_KEY]` (`1`) -> (`*`) `FACT_FLIGHTS[ROUTE_KEY]` (**Active**)
- [ ] Set sort-by columns: `DIM_DATE[MONTH_NAME]` & `MONTH_ABBR` sorted by `MONTH_NUM`; `DIM_DATE[DAY_NAME]` sorted by `DAY_OF_WEEK`.

---

## Step 4: Create Parameter & DAX `_Measures` Table
- [ ] *Modeling -> New Parameter -> Numeric Range*: Name = `Route Threshold`, Min = `100`, Max = `1000`, Increment = `100`, Default = `300`.
- [ ] Create `_Measures` table (*Home -> Enter Data*) and add all measures from `powerbi/dax_measures.md`.
- [ ] Format count measures as `#,##0`, rates as `0.00"%"`, and delay measures as `0.00" min"`.
- [ ] Smoke-check headline KPIs against `reports/kpi_results_2024.json`:
  - `Total Scheduled Flights` = `7,079,061`
  - `Cancellation Rate (%)` = `1.36%`
  - `Avg Arrival Delay (min)` = `7.10 min`
  - `On-Time Rate (%)` = `79.18%`

---

## Step 5: Build Global Slicers & All 5 Dashboard Pages
Add shared slicers across every page (sync via *View -> Sync slicers*): `DIM_DATE[MONTH_NAME]`, `DIM_AIRLINE[AIRLINE_NAME]`, `DIM_AIRPORT[STATE_CODE]`, `DIM_AIRPORT[AIRPORT_CODE]`, `DIM_ROUTE[ROUTE_CODE]`, and `FACT_FLIGHTS[FLIGHT_STATUS]`.

- [ ] **Page 1 — Executive Overview:** 7 KPI cards, Monthly Flights vs. Cancellation Rate combo chart, Monthly Avg Arrival vs. Departure Delay line chart, Airline Avg Arrival Delay bar (conditional `[Delay Direction Color]`), Flight Status donut.
- [ ] **Page 2 — Airline Performance:** Reliability KPI strip, Arrival vs. Departure Delay bar, Cancellation Rate bar, On-Time Rate bar (`80%` target line), Airline Ranking matrix (`[Airline Avg Arrival Delay Rank]`, Delayed-Only Delay).
- [ ] **Page 3 — Airport Performance:** `>= 10,000` flights visual filter, Top 15 Origin Delay bar, Origin vs. Destination scatter (`[Avg Arrival Delay (min)]` vs. `[Dest Avg Arrival Delay (min)]`), Top 15 Origin Cancellation Rate bar, Airport Ranking table.
- [ ] **Page 4 — Route Analysis:** `Route Threshold` slicer, Top 5 Worst Routes (`[Route Avg Arrival Delay (Qualified)]`), Route Delay vs. Cancellation scatter, Top Volume Routes bar, Drill-down Matrix (`ORIGIN_CODE` -> `DEST_CODE` -> `AIRLINE_NAME`).
- [ ] **Page 5 — Time-Based Analysis (Monthly Trends):** Monthly Avg Arrival Delay & Cancellation Rate chart, Day-of-Week bar, Hourly Propagation line (`CRS_DEP_HOUR` `0..23`), `DAY_NAME` x `CRS_DEP_HOUR` heatmap matrix, `DELAY_SEVERITY` stacked bar.
- [ ] Configure a shared **Tooltip Page** and save as `powerbi/Airline_Delay_Cancellation_2024.pbix`.
