# Benchmark Verification & Reconciliation Report

**Verification Script:** [tests/test_kpi_validation.py](../tests/test_kpi_validation.py)  
**KPI Output Verified:** [reports/kpi_results_2024.json](kpi_results_2024.json)  
**Official External Benchmark Source:** U.S. Department of Transportation (USDOT) / Bureau of Transportation Statistics (BTS) *Air Travel Consumer Report (ATCR)* covering **December 2024 and Full Calendar Year 2024** ([transportation.gov](https://www.transportation.gov/individuals/aviation-consumer-protection/air-travel-consumer-reports-2024)).

---

## 1. System-Wide Reconciliation (2024 BTS Data vs. Official USDOT ATCR)

| Reporting Period & Metric | Official USDOT ATCR Benchmark | Our Calculated Value (Scheduled-Flight Denom.) | Our Core A14 Value (Completed-Flight Denom.) | Absolute Diff (Compatible Denom.) | Explanation of Definition Difference |
|---|---:|---:|---:|---:|---|
| **Full Year 2024 On-Time Arrival Rate** | `78.10%` | `77.91%` | `79.18%` | `-0.19 pp` | ATCR reports **marketing carrier networks** and counts cancelled/diverted flights as not on-time in the scheduled-flight denominator; our Part 234 dataset covers **operating carriers** (`7,079,061` rows). |
| **Full Year 2024 Cancellation Rate** | `1.4%` | `1.36%` | `1.36%` | `-0.04 pp` | Exact round match (`1.3606%` rounds to `1.4%`). |
| **December 2024 On-Time Arrival Rate** | `78.0%` | `78.08%` | `78.85%` | `+0.08 pp` | Within rounding/scope tolerance across `590,581` Part 234 operating flights vs `631,944` marketing carrier flights. |
| **December 2024 Cancellation Rate** | `0.7%` | `0.70%` | `0.70%` | `0.00 pp` | Exact match (`0.7029%` rounds to `0.7%`). |

---

## 2. Three-Airline Official Benchmark Reconciliation

To ensure clean carrier-definition comparability, we selected **three reporting carriers whose BTS Part 234 operating code corresponds 1:1 with their DOT ATCR Table 1 marketing brand** (unlike mainline legacy carriers `DL`, `AA`, `UA`, whose ATCR network figures bundle regional partner airlines `9E`, `MQ`, `OH`, `OO`, `YX`):

1. **Hawaiian Airlines (`HA`)**
2. **Southwest Airlines (`WN`)**
3. **JetBlue Airways (`B6`)**

*(Supplemental check also included for **Frontier Airlines `F9`**.)*

### A. December 2024 Carrier Comparison (Compatible DOT ATCR Scheduled Denominator)

| Airline (Code) | Official DOT ATCR Dec 2024 On-Time Rate | Calculated Dec 2024 On-Time Rate (Scheduled Denom.) | Calculated Dec 2024 A14 Rate (Completed Denom.) | Abs. Diff vs. DOT (pp) | Rel. % Diff | Official DOT Dec 2024 Cancel Rate | Calculated Dec 2024 Cancel Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Hawaiian Airlines (`HA`)** | `83.6%` | `83.56%` | `84.14%` | `-0.04 pp` | `-0.05%` | *(Top reliability tier)* | `0.52%` |
| **Southwest Airlines (`WN`)** | `79.9%` | `79.94%` | `80.54%` | `+0.04 pp` | `+0.05%` | `0.5%` | `0.49%` |
| **JetBlue Airways (`B6`)** | `68.3%` | `68.34%` | `69.30%` | `+0.04 pp` | `+0.06%` | *(Not itemized in ATCR summary)* | `1.10%` |
| **Frontier Airlines (`F9`)** *(Supplemental)* | `75.0%` | `75.05%` | `75.66%` | `+0.05 pp` | `+0.07%` | *(Not itemized in ATCR summary)* | `0.64%` |

### B. Full-Year 2024 Carrier Summary (Calculated from 7,079,061 Part 234 Records)

| Airline (Code) | Scheduled Flights | Operated Flights | Cancelled Flights | Cancel Rate (%) | Avg Dep Delay (min) | Avg Arr Delay (min) | A14 On-Time Rate (Completed Denom.) | Scheduled-Denom. On-Time Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hawaiian Airlines (`HA`)** | `78,530` | `77,708` | `822` | `1.05%` | `5.46` | `4.25` | `84.55%` | `83.58%` |
| **Southwest Airlines (`WN`)** | `1,419,419` | `1,407,647` | `11,772` | `0.83%` | `11.74` | `5.13` | `79.40%` | `78.57%` |
| **JetBlue Airways (`B6`)** | `240,282` | `236,547` | `3,735` | `1.55%` | `17.40` | `10.74` | `74.49%` | `73.07%` |

---

## 3. Why Definitions Differ & Reconciliation Takeaways

1. **Denominator Definition (A14 Completed vs. Scheduled Flights):**
   - Our primary KPI (`On-Time Rate %`) uses **completed flights with valid `ARR_DELAY_MIN`** as the denominator (`5,515,281 / 6,965,247 = 79.18%` full year), strictly matching Section 8 KPI rules.
   - USDOT's *Air Travel Consumer Report* counts cancelled and diverted flights as "not arriving on time" in the denominator (`5,515,281 / 7,079,061 = 77.91%` full year; `461,111 / 590,581 = 78.08%` in Dec 2024).
   - Once aligned to the ATCR scheduled-flight denominator, **HA (`83.56%` vs `83.6%`)**, **WN (`79.94%` vs `79.9%`, cancel `0.49%` vs `0.5%`)**, and **B6 (`68.34%` vs `68.3%`)** reconcile within **`0.04` percentage points** (pure 1-decimal rounding precision).
2. **Operating vs. Marketing Carrier Grouping:**
   - For mainline-plus-regional networks (e.g., `DL` alone vs. *Delta Network* including `9E` and SkyWest `OO` Delta Connection flights), Part 234 operating-carrier records cannot be summed without marketing-carrier tags, so single-brand operating carriers (`HA`, `WN`, `B6`) provide the cleanest, non-distorted benchmark match.
3. **Python & SQL Formula Reconciliation:**
   - All 15 carriers and 12 months match identically between Phase 2 chunked EDA and Phase 7 Parquet Star Schema KPIs (`tests/test_kpi_validation.py` verified).
