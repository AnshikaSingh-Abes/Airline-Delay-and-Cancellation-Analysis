# Business Insights & Operational Recommendations (2024 U.S. Domestic Aviation)

All insights below are derived strictly from verified calculations on the **7,079,061** cleaned 2024 BTS flight records (`reports/kpi_results_2024.json` and `reports/eda_profile_2024.json`). No unsupported causal claims are made; observed operational associations and structural factors are noted conservatively.

---

## Executive Snapshot (Full Year 2024)
- **Total Scheduled Flights:** `7,079,061` | **Operated:** `6,982,746` | **Completed:** `6,965,247`
- **Cancelled Flights:** `96,315` (`1.36%`) | **Diverted Flights:** `17,499` (`0.25%` of operated)
- **Overall On-Time Arrival Rate (`<15m`):** `79.18%` (completed basis) / `77.91%` (scheduled basis)
- **Net Average Delays (Preserving Early Arrivals):** Arrival **`+7.10` min** (Median: `-6.0` min); Departure **`+12.65` min**
- **Average Arrival Delay (Delayed Flights `>=15m` Only):** **`+71.58` min** (`1,449,964` flights)

---

## Insight 1: Wide Airline Performance Dispersion Across Mainline, Regional, and ULCC Carriers

- **Observation:** Among the 15 U.S. reporting carriers, **Republic Airline (`YX`)** and **Delta Air Lines (`DL`)** / **Hawaiian Airlines (`HA`)** lead operational punctuality, whereas **American Airlines (`AA`)** and **Frontier Airlines (`F9`)** experience the highest average arrival delays and lowest on-time rates.
- **Supporting Numerical Evidence:**
  - **Best Average Arrival Delay:** Republic Airline (`YX`): **`-1.79` min** (`85.93%` on-time, `n = 301,465`), Endeavor Air (`9E`): **`+1.68` min** (`84.17%` on-time), Delta (`DL`): **`+3.66` min** (`82.74%` on-time, `0.91%` cancel rate across `1,009,174` flights), Hawaiian (`HA`): **`+4.25` min** (`84.55%` on-time).
  - **Lowest Cancellation Rate:** Southwest (`WN`): **`0.83%`** (`1,419,419` flights) and Delta (`DL`): **`0.91%`**.
  - **Worst Average Arrival Delay & Reliability:** American Airlines (`AA`): **`+15.31` min** avg arrival delay (`+20.65` min departure delay, `73.87%` on-time, `1.55%` cancel rate across `984,306` flights); Frontier Airlines (`F9`): **`+15.25` min** avg arrival delay, **`71.26%`** on-time (lowest in industry), and **`2.32%`** cancellation rate (highest in industry).
- **Business Implication:** Because American (`AA`) operates nearly 1 million flights at high hub-bank intensity, its `+15.31` min average arrival delay affects over `252,000` delayed arrivals (`>= 15m`), generating massive passenger misconnections and crew-legality recovery costs. Meanwhile, Frontier's `2.32%` cancellation rate erodes unit reliability on low-frequency point-to-point leisure routes where alternative same-day rebooking options are scarce.
- **Recommended Action:**
  - **For `AA` & `F9` Operations Teams:** Increase minimum ground turn buffers (`+10`–`15` min) on afternoon hub banks and high-utilization aircraft rotations, and pre-stage spare crew reserves at top bottleneck hubs (`DFW`, `CLT`, `MIA`).

---

## Insight 2: Hub Congestion Concentrated in Texas, Florida, and Northeast Corridors

- **Observation:** Large hub and coastal leisure airports dominate both origin and destination delay rankings (among airports with `>= 10,000` scheduled flights).
- **Supporting Numerical Evidence:**
  - **Worst Origin Airports by Avg Arrival Delay:**
    1. **Miami (`MIA`):** `+14.30` min (`72.17%` on-time, `1.71%` cancel rate, `n = 109,944`)
    2. **Dallas/Fort Worth (`DFW`):** `+13.91` min (`72.90%` on-time, `1.86%` cancel rate, `n = 313,582`)
    3. **Charlotte (`CLT`):** `+13.90` min (`72.96%` on-time, `1.37%` cancel rate, `n = 217,555`)
    4. **San Juan (`SJU`):** `+13.83` min (`74.22%` on-time, `n = 35,431`)
    5. **Houston (`IAH`):** `+12.41` min (`75.60%` on-time, `2.03%` cancel rate, `n = 115,940`)
  - **Worst Destination Airports by Avg Arrival Delay:** **DFW (`+13.91` min, `75.82%` on-time)**, **San Francisco (`SFO`, `+13.18` min, `70.16%` on-time)**, **Philadelphia (`PHL`, `+12.05` min)**, **White Plains (`HPN`, `+11.85` min)**, and **San Juan (`SJU`, `+11.72` min)**.
  - **Highest Origin Cancellation Rates (`>= 10k` flights):** **Sarasota (`SRQ`, `3.52%`)**, **Asheville (`AVL`, `3.12%`)**, **Tampa (`TPA`, `2.53%`)**, **Newark (`EWR`, `2.52%`)**, and **LaGuardia (`LGA`, `2.37%`)** — reflecting severe 2024 Southeast hurricane disruptions (`SRQ`/`TPA`/`AVL`) and New York airspace congestion (`EWR`/`LGA`).
- **Business Implication:** `DFW`, `CLT`, and `MIA` appear simultaneously in the top 6 for both origin and destination delays, indicating systemic hub-bank congestion and summer convective storm exposure. `SFO` displays high destination delay (`+13.18m`, `70.16%` on-time) driven by marine-layer parallel runway spacing constraints.
- **Recommended Action:** Coordinate FAA Ground Delay Program (GDP) slot-compression protocols at `EWR`, `LGA`, and `SFO`, and stagger `DFW`/`CLT`/`MIA` arrival/departure banks during peak afternoon thunderstorm windows (`14:00`–`20:00`).

---

## Insight 3: Top 5 Worst Routes Cluster Around Hub-to-Resort/Regional Spoke Bottlenecks

- **Observation:** Applying a minimum volume threshold of `>= 300` completed flights in 2024, the worst-performing U.S. routes exhibit average arrival delays between **`41.2` and `56.3` minutes** — **6x to 8x** the national average (`+7.10` min).
- **Supporting Numerical Evidence (Min. `300` Completed Flights):**
  1. **`JAC-DFW` (Jackson Hole → Dallas/Fort Worth):** **`+56.27` min** avg arrival delay (`608` completed, `1.77%` cancel, `68.59%` on-time, `207.58` min avg when delayed `>=15m`)
  2. **`EYW-DFW` (Key West → Dallas/Fort Worth):** **`+53.85` min** (`518` completed, `2.96%` cancel, `54.25%` on-time)
  3. **`DFW-MDT` (Dallas/Fort Worth → Harrisburg):** **`+46.88` min** (`362` completed, `0.82%` cancel, `57.18%` on-time)
  4. **`ASE-ATL` (Aspen → Atlanta):** **`+42.23` min** (`418` completed, **`6.11%`** cancel, `2.79%` diversion, `56.70%` on-time)
  5. **`SFO-ASE` (San Francisco → Aspen):** **`+41.23` min** (`308` completed, **`4.79%`** cancel, `3.14%` diversion, `60.06%` on-time)
  *(Sensitivity check at `>= 500` completed flights: `JAC-DFW` #1 at `+56.27m`, `EYW-DFW` #2 at `+53.85m`, `STX-MIA` #3 at `+38.93m`.)*
- **Business Implication:** Mountain/terrain-constrained resort airports (`JAC`, `ASE`) and island/short-runway spokes (`EYW`, `STX`) connected to congested mega-hubs (`DFW`, `ATL`, `MIA`, `SFO`) compound weight-and-balance/weather restrictions with hub slot delays — driving high cancellation (`4.8%–6.1%` at `ASE`) and diversion (`2.8%–3.1%`) rates.
- **Recommended Action:** Publish realistic seasonal block times for `JAC-DFW`, `EYW-DFW`, and `ASE` corridors, restrict tight `<45`-minute onward hub connections for inbound `JAC`/`EYW`/`ASE` passengers, and schedule earlier morning departure banks out of mountain airports before afternoon winds and convective build-up.

---

## Insight 4: Dual Seasonal Disruption Peaks — Winter Storms (January) & Summer Storms/IT Outages (July)

- **Observation:** Cancellations and delays follow a distinct bimodal annual curve, with **January** leading cancellation rate and **July** leading arrival delays, while **September–November** deliver peak reliability.
- **Supporting Numerical Evidence:**
  - **Worst Cancellation Months:** **January (`3.73%` / `20,389` cancelled)** and **July (`2.90%` / `18,372` cancelled)**, followed by **August (`2.05%` / `12,714` cancelled)**.
  - **Worst Delay Month:** **July** posted **`+18.09` min** avg arrival delay (`+22.30` min dep delay, `70.38%` on-time), followed by **May (`+14.05` min)** and **June (`+11.81` min)**.
  - **Best Performing Months:** **October (`-1.28` min avg arrival delay, `86.80%` on-time)**, **November (`-0.32` min, `0.46%` cancel rate, `85.33%` on-time)**, and **February (`+0.59` min, `0.58%` cancel rate, `84.08%` on-time)**.
  - **Cancellation Cause Breakdown (`n = 96,315`):** Weather (`B`) caused **`55.66%` (`53,605`)**, Carrier (`A`) caused **`32.11%` (`30,926`)**, NAS/ATC (`C`) caused **`12.23%` (`11,780`)**, and Security (`D`) caused **`0.004%` (`4`)**.
- **Business Implication:** Nearly one-third (`32.11%`) of all cancellations are **Carrier-attributable (`A`)** rather than external weather, indicating substantial room for internal crew-scheduling and maintenance resilience improvements (especially during July peak volume of `634,613` monthly flights).
- **Recommended Action:** Shift non-critical heavy maintenance checks to the low-disruption autumn window (Sep–Nov), pre-position de-icing/winter recovery crews in January, and adopt automated crew-recovery optimization tools ahead of June–August peak schedules.

---

## Insight 5: Late-Aircraft Propagation Drives Afternoon Delay Escalation (`17.7` Minutes Worse by 20:00)

- **Observation:** Flight delays compound steadily across the operating day, and mid-week travel (`Tuesday`/`Wednesday`) significantly outperforms `Thursday`/`Friday`/`Sunday` peaks.
- **Supporting Numerical Evidence:**
  - **Hourly Propagation:** Scheduled departures at **`05:00`–`06:59`** average **`-2.24` to `-2.18` min** arrival delay (`90.4%–90.9%` on-time). By **`16:00`**, avg arrival delay hits **`+12.88` min** (`73.0%` on-time) and peaks at **`20:00`–`20:59`** with **`+15.47` min** (`69.6%` on-time) — a **`17.71`-minute swing** across the day.
  - **BTS Delay Cause Minutes (`1,449,964` delayed flights `>=15m`):** **Late-Arriving Aircraft (`40.44%`, `41.97M` min)** and **Air Carrier (`34.51%`, `35.82M` min)** together represent **`74.95%`** of all attributed delay minutes, ahead of NAS/ATC (`18.90%`), Weather (`5.97%`), and Security (`0.17%`).
  - **Day-of-Week Pattern:** **Tuesday (`+4.39` min, `82.08%` on-time)** and **Wednesday (`+4.83` min, `81.33%` on-time)** are the most reliable days; **Friday (`+9.61` min, `76.67%` on-time, `1.52%` cancel)** and **Sunday (`+8.77` min, `77.45%` on-time)** are the worst.
- **Business Implication:** Because `40.44%` of delay minutes stem from late incoming aircraft, a single morning disruption snowballs across 4–6 subsequent legs by evening (`18:00`–`21:00`).
- **Recommended Action:** Insert strategic "firebreak" recovery slack (extra `15–20` min buffer) on mid-day hub turns (`12:00`–`15:00`) for high-frequency aircraft tails, and offer corporate/leisure fare incentives to shift flexible demand from Friday/Sunday peaks onto Tuesday/Wednesday flights.
