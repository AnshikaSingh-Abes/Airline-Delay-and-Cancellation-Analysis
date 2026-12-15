# Business Problem Statement & Project Scope

## 1. Industry Context
In U.S. commercial aviation, flight delays and cancellations directly degrade passenger trust, disrupt downstream aircraft and crew rotations, strain airport gate and runway capacity, and create substantial direct operating costs (fuel burn, crew overtime, passenger rebooking, and compensation).

The U.S. Department of Transportation (USDOT) Bureau of Transportation Statistics (BTS) mandates under **14 CFR Part 234** that large U.S. certificated passenger carriers (those accounting for at least 0.5% of domestic scheduled-service passenger revenues) report flight-level on-time performance, delay causes, cancellations, and diversions monthly.

## 2. Core Business Questions
Airline operations and network-planning teams require an accurate, reconciled analytical platform to answer seven core questions:

1. **Airline Arrival Performance:** Which reporting airlines experience the highest and lowest average arrival delays?
2. **Airport Congestion & Reliability:** Which origin and destination airports experience the highest average delays and cancellation rates?
3. **Route-Level Bottlenecks:** Which city-pair / airport-pair routes exhibit the worst operational performance (subject to minimum flight volume thresholds)?
4. **Seasonal & Monthly Cancellation Patterns:** During which months do flight cancellations spike, and how do cancellation rates vary across the calendar year?
5. **Overall Cancellation Frequency:** What share of scheduled flights are cancelled versus operated, and what are the primary cancellation codes (`A` Carrier, `B` Weather, `C` National Airspace System, `D` Security)?
6. **Operational Improvement Targets:** Which airlines, airports, and high-frequency routes require prioritized operational intervention?
7. **Temporal Delay Patterns:** How do flight delays vary across months, days of the week, and scheduled departure hours?

## 3. Analytical Objectives & Architecture
- **Source Dataset:** Complete calendar year **2024** (`2024-01` through `2024-12`) from the BTS *Reporting Carrier On-Time Performance (1987–present)* dataset.
- **Data Engineering (Python):** Reproducible ingestion, schema standardization, business-aware missing-value handling, preservation of early arrivals (negative delays) and cancelled flights, and automated data-quality testing.
- **Relational Data Warehouse (Oracle SQL):** Star Schema (`FACT_FLIGHTS` + `DIM_DATE`, `DIM_AIRLINE`, `DIM_AIRPORT` role-playing origin/destination, `DIM_ROUTE`) with constraints, indexes, analytical queries, and BI views.
- **KPI Standardization & Verification:** Identical mathematical KPI definitions across Python, Oracle SQL, and Power BI DAX, plus external benchmark reconciliation for three major carriers against official DOT/BTS published statistics.
- **Executive BI & Recommendations:** Multi-page Power BI operational dashboard design, DAX measures, and evidence-backed operational recommendations.
