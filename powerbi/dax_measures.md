# Power BI DAX Measures Library

All DAX measures strictly match the formulas in `docs/kpi_definitions.md`, `src/kpi_analysis.py`, and `sql/05_business_analysis_queries.sql`.

> **Data Model Relationships:**
> - `FACT_FLIGHTS[DATE_KEY]` -> `DIM_DATE[DATE_KEY]` (Many-to-One, Active)
> - `FACT_FLIGHTS[AIRLINE_KEY]` -> `DIM_AIRLINE[AIRLINE_KEY]` (Many-to-One, Active)
> - `FACT_FLIGHTS[ORIGIN_AIRPORT_KEY]` -> `DIM_AIRPORT[AIRPORT_KEY]` (Many-to-One, Active)
> - `FACT_FLIGHTS[DEST_AIRPORT_KEY]` -> `DIM_AIRPORT[AIRPORT_KEY]` (Many-to-One, Inactive — activated via `USERELATIONSHIP`, or use `VW_DIM_DEST_AIRPORT`)
> - `FACT_FLIGHTS[ROUTE_KEY]` -> `DIM_ROUTE[ROUTE_KEY]` (Many-to-One, Active)

---

## 1. Volume & Status Measures

```dax
Total Scheduled Flights =
COUNTROWS ( FACT_FLIGHTS )

Total Operated Flights =
CALCULATE (
    COUNTROWS ( FACT_FLIGHTS ),
    FACT_FLIGHTS[IS_CANCELLED] = 0
)

Total Completed Flights =
CALCULATE (
    COUNTROWS ( FACT_FLIGHTS ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed"
)

Total Cancelled Flights =
CALCULATE (
    COUNTROWS ( FACT_FLIGHTS ),
    FACT_FLIGHTS[IS_CANCELLED] = 1
)

Total Diverted Flights =
CALCULATE (
    COUNTROWS ( FACT_FLIGHTS ),
    FACT_FLIGHTS[IS_DIVERTED] = 1
)
```

---

## 2. Cancellation & On-Time Performance Rates

```dax
Cancellation Rate (%) =
DIVIDE (
    [Total Cancelled Flights],
    [Total Scheduled Flights],
    0
) * 100

Diversion Rate (%) =
DIVIDE (
    [Total Diverted Flights],
    [Total Operated Flights],
    0
) * 100

Completed With Valid Arrival Delay =
CALCULATE (
    COUNT ( FACT_FLIGHTS[ARR_DELAY_MIN] ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed"
)

On-Time Completed Flights =
CALCULATE (
    COUNTROWS ( FACT_FLIGHTS ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed",
    FACT_FLIGHTS[IS_ON_TIME] = 1
)

On-Time Rate (%) =
DIVIDE (
    [On-Time Completed Flights],
    [Completed With Valid Arrival Delay],
    0
) * 100
```

---

## 3. Arrival & Departure Delay Measures

```dax
Avg Arrival Delay (min) =
CALCULATE (
    AVERAGE ( FACT_FLIGHTS[ARR_DELAY_MIN] ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed"
)

Avg Departure Delay (min) =
CALCULATE (
    AVERAGE ( FACT_FLIGHTS[DEP_DELAY_MIN] ),
    FACT_FLIGHTS[IS_CANCELLED] = 0
)

Avg Arrival Delay - Delayed Flights Only (min) =
CALCULATE (
    AVERAGE ( FACT_FLIGHTS[ARR_DELAY_MIN] ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed",
    FACT_FLIGHTS[ARR_DELAY_MIN] >= 15
)

Avg Positive Arrival Delay Penalty (min) =
CALCULATE (
    AVERAGE ( FACT_FLIGHTS[ARR_DELAY_POS_MIN] ),
    FACT_FLIGHTS[FLIGHT_STATUS] = "Completed"
)
```

---

## 4. Destination Airport Role-Playing Measures

*(Uses the inactive relationship `FACT_FLIGHTS[DEST_AIRPORT_KEY] -> DIM_AIRPORT[AIRPORT_KEY]` so both Origin and Destination KPIs can slice `DIM_AIRPORT` cleanly.)*

```dax
Dest Scheduled Flights =
CALCULATE (
    [Total Scheduled Flights],
    USERELATIONSHIP ( FACT_FLIGHTS[DEST_AIRPORT_KEY], DIM_AIRPORT[AIRPORT_KEY] )
)

Dest Cancelled Flights =
CALCULATE (
    [Total Cancelled Flights],
    USERELATIONSHIP ( FACT_FLIGHTS[DEST_AIRPORT_KEY], DIM_AIRPORT[AIRPORT_KEY] )
)

Dest Cancellation Rate (%) =
DIVIDE ( [Dest Cancelled Flights], [Dest Scheduled Flights], 0 ) * 100

Dest Avg Arrival Delay (min) =
CALCULATE (
    [Avg Arrival Delay (min)],
    USERELATIONSHIP ( FACT_FLIGHTS[DEST_AIRPORT_KEY], DIM_AIRPORT[AIRPORT_KEY] )
)

Dest On-Time Rate (%) =
CALCULATE (
    [On-Time Rate (%)],
    USERELATIONSHIP ( FACT_FLIGHTS[DEST_AIRPORT_KEY], DIM_AIRPORT[AIRPORT_KEY] )
)
```

---

## 5. Ranking, Route Threshold & Conditional Formatting Helpers

```dax
Min Route Flight Threshold =
SELECTEDVALUE ( 'Route Threshold'[Route Threshold], 300 )

Route Avg Arrival Delay (Qualified) =
IF (
    [Completed With Valid Arrival Delay] >= [Min Route Flight Threshold],
    [Avg Arrival Delay (min)],
    BLANK ()
)

Airline Avg Arrival Delay Rank =
IF (
    HASONEVALUE ( DIM_AIRLINE[AIRLINE_CODE] ),
    RANKX (
        ALLSELECTED ( DIM_AIRLINE[AIRLINE_CODE] ),
        [Avg Arrival Delay (min)],
        ,
        ASC,
        DENSE
    )
)

Delay Direction Color =
VAR _Delay = [Avg Arrival Delay (min)]
RETURN
IF (
    ISBLANK ( _Delay ), "#64748B",
    IF ( _Delay < 0, "#008080",
        IF ( _Delay < 10, "#1B365D", "#C0392B" )
    )
)
```
