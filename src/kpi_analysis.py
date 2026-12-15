"""
Phase 7: KPI Calculation & Analytical Query Engine (Python Reference Implementation).

Reads cleaned Star Schema tables from `data/processed/` using columnar Parquet
projection and computes all 18 analytical queries matching the exact formulas in
`docs/kpi_definitions.md` and `sql/05_business_analysis_queries.sql`.

Outputs:
  - reports/kpi_results_2024.json
  - reports/figures/kpi_01_top5_worst_routes.png
  - reports/figures/kpi_02_airport_performance.png
  - reports/figures/kpi_03_delay_severity.png
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIG_DIR = REPORTS_DIR / "figures"

KPI_COLS = [
    "DATE_KEY",
    "AIRLINE_KEY",
    "ORIGIN_AIRPORT_KEY",
    "DEST_AIRPORT_KEY",
    "ROUTE_KEY",
    "CRS_DEP_HOUR",
    "DEP_DELAY_MIN",
    "ARR_DELAY_MIN",
    "ARR_DELAY_POS_MIN",
    "IS_ON_TIME",
    "IS_CANCELLED",
    "CANCELLATION_CODE",
    "CANCELLATION_REASON",
    "IS_DIVERTED",
    "FLIGHT_STATUS",
    "DELAY_SEVERITY",
    "CARRIER_DELAY_MIN",
    "WEATHER_DELAY_MIN",
    "NAS_DELAY_MIN",
    "SECURITY_DELAY_MIN",
    "LATE_AIRCRAFT_DELAY_MIN",
]


def _agg_kpis(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Compute standardized KPIs identically to Oracle SQL views."""
    df = df.assign(
        _sched=1,
        _oper=(df["IS_CANCELLED"] == 0).astype(np.int64),
        _comp=(df["FLIGHT_STATUS"] == "Completed").astype(np.int64),
        _canc=df["IS_CANCELLED"].astype(np.int64),
        _div=df["IS_DIVERTED"].astype(np.int64),
        _ontime=(df["IS_ON_TIME"] == 1).astype(np.int64),
        _arr_valid=df["ARR_DELAY_MIN"].notna().astype(np.int64),
        _dep_valid=(df["IS_CANCELLED"] == 0) & df["DEP_DELAY_MIN"].notna(),
        _arr_sum=df["ARR_DELAY_MIN"].fillna(0.0).astype(np.float64),
        _arr_pos_sum=df["ARR_DELAY_POS_MIN"].fillna(0.0).astype(np.float64),
        _dep_sum=np.where(df["IS_CANCELLED"] == 0, df["DEP_DELAY_MIN"].fillna(0.0), 0.0),
        _del15_cnt=(df["ARR_DELAY_MIN"] >= 15).fillna(False).astype(np.int64),
        _del15_sum=np.where((df["ARR_DELAY_MIN"] >= 15).fillna(False), df["ARR_DELAY_MIN"], 0.0),
    )
    df["_dep_valid_i"] = df["_dep_valid"].astype(np.int64)

    g = df.groupby(group_cols, as_index=False).agg(
        scheduled_flights=("_sched", "sum"),
        operated_flights=("_oper", "sum"),
        completed_flights=("_comp", "sum"),
        cancelled_flights=("_canc", "sum"),
        diverted_flights=("_div", "sum"),
        ontime_flights=("_ontime", "sum"),
        arr_valid_cnt=("_arr_valid", "sum"),
        dep_valid_cnt=("_dep_valid_i", "sum"),
        arr_delay_sum=("_arr_sum", "sum"),
        arr_pos_delay_sum=("_arr_pos_sum", "sum"),
        dep_delay_sum=("_dep_sum", "sum"),
        delayed15_cnt=("_del15_cnt", "sum"),
        delayed15_sum=("_del15_sum", "sum"),
    )

    g["cancel_rate_pct"] = (g["cancelled_flights"] * 100.0 / g["scheduled_flights"]).round(4)
    g["diversion_rate_pct"] = (g["diverted_flights"] * 100.0 / g["operated_flights"].replace(0, np.nan)).round(4)
    g["avg_dep_delay_min"] = (g["dep_delay_sum"] / g["dep_valid_cnt"].replace(0, np.nan)).round(4)
    g["avg_arr_delay_min"] = (g["arr_delay_sum"] / g["arr_valid_cnt"].replace(0, np.nan)).round(4)
    g["avg_arr_delay_pos_min"] = (g["arr_pos_delay_sum"] / g["arr_valid_cnt"].replace(0, np.nan)).round(4)
    g["avg_arr_delay_delayed_only_min"] = (g["delayed15_sum"] / g["delayed15_cnt"].replace(0, np.nan)).round(4)
    g["ontime_rate_pct"] = (g["ontime_flights"] * 100.0 / g["arr_valid_cnt"].replace(0, np.nan)).round(4)
    # DOT ATCR compatible on-time rate (cancelled & diverted counted as not on-time in scheduled denominator)
    g["ontime_rate_scheduled_denom_pct"] = (g["ontime_flights"] * 100.0 / g["scheduled_flights"]).round(4)

    drop_work = [
        "arr_valid_cnt",
        "dep_valid_cnt",
        "arr_delay_sum",
        "arr_pos_delay_sum",
        "dep_delay_sum",
        "delayed15_cnt",
        "delayed15_sum",
    ]
    return g.drop(columns=drop_work)


def run_kpi_analysis(min_route_flights: int = 300, min_airport_flights: int = 10_000) -> dict:
    for fname in ["dim_date.csv", "dim_airline.csv", "dim_airport.csv", "dim_route.csv", "fact_flights.parquet"]:
        if not (PROCESSED_DIR / fname).exists():
            raise FileNotFoundError(f"Missing {PROCESSED_DIR / fname}; run src/data_cleaning.py first.")
    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    dim_airline = pd.read_csv(PROCESSED_DIR / "dim_airline.csv")
    dim_airport = pd.read_csv(PROCESSED_DIR / "dim_airport.csv")
    dim_route = pd.read_csv(PROCESSED_DIR / "dim_route.csv")

    fact = pd.read_parquet(PROCESSED_DIR / "fact_flights.parquet", columns=KPI_COLS)

    # 1. Executive Overall KPIs (Q1-Q4)
    overall_df = _agg_kpis(fact.assign(_ALL=1), ["_ALL"]).drop(columns=["_ALL"])
    overall = overall_df.iloc[0].to_dict()
    overall = {k: (int(v) if isinstance(v, (np.integer, int)) else float(v)) for k, v in overall.items()}

    # 2. Airline Performance (Q5, Q6, Q12, Q16)
    al_kpis = _agg_kpis(fact, ["AIRLINE_KEY"]).merge(dim_airline, on="AIRLINE_KEY", how="left")
    al_kpis = al_kpis.sort_values("avg_arr_delay_min", ascending=False).reset_index(drop=True)

    # 3. Monthly Trends (Q9, Q10)
    fact_with_date = fact.merge(
        dim_date[["DATE_KEY", "YEAR_NUM", "MONTH_NUM", "MONTH_NAME", "MONTH_ABBR", "DAY_OF_WEEK", "DAY_NAME", "IS_WEEKEND"]],
        on="DATE_KEY",
        how="left",
    )
    monthly_kpis = _agg_kpis(fact_with_date, ["YEAR_NUM", "MONTH_NUM", "MONTH_NAME", "MONTH_ABBR"]).sort_values("MONTH_NUM")

    # December 2024 Carrier-level Breakdown (for official DOT Dec 2024 ATCR comparison)
    dec_fact = fact_with_date[fact_with_date["MONTH_NUM"] == 12]
    dec_airline_kpis = _agg_kpis(dec_fact, ["AIRLINE_KEY"]).merge(dim_airline, on="AIRLINE_KEY", how="left")
    dec_overall = _agg_kpis(dec_fact.assign(_ALL=1), ["_ALL"]).drop(columns=["_ALL"]).iloc[0].to_dict()

    # 4. Origin & Destination Airport Performance (Q7, Q8, Q13)
    orig_kpis = _agg_kpis(fact, ["ORIGIN_AIRPORT_KEY"]).merge(
        dim_airport, left_on="ORIGIN_AIRPORT_KEY", right_on="AIRPORT_KEY", how="left"
    )
    orig_qual = orig_kpis[orig_kpis["scheduled_flights"] >= min_airport_flights].sort_values(
        "avg_arr_delay_min", ascending=False
    )
    orig_cancel_qual = orig_kpis[orig_kpis["scheduled_flights"] >= min_airport_flights].sort_values(
        "cancel_rate_pct", ascending=False
    )

    dest_kpis = _agg_kpis(fact, ["DEST_AIRPORT_KEY"]).merge(
        dim_airport, left_on="DEST_AIRPORT_KEY", right_on="AIRPORT_KEY", how="left"
    )
    dest_qual = dest_kpis[dest_kpis["scheduled_flights"] >= min_airport_flights].sort_values(
        "avg_arr_delay_min", ascending=False
    )

    # 5. Route Performance & Top 5 Worst Routes (Q11)
    route_kpis = _agg_kpis(fact, ["ROUTE_KEY"]).merge(dim_route, on="ROUTE_KEY", how="left")
    route_qual = route_kpis[route_kpis["completed_flights"] >= min_route_flights].sort_values(
        "avg_arr_delay_min", ascending=False
    )
    route_qual_100 = route_kpis[route_kpis["completed_flights"] >= 100].sort_values(
        "avg_arr_delay_min", ascending=False
    )
    route_qual_500 = route_kpis[route_kpis["completed_flights"] >= 500].sort_values(
        "avg_arr_delay_min", ascending=False
    )

    # 6. Day of Week (Q14) & Scheduled Departure Hour (Q15)
    dow_kpis = _agg_kpis(fact_with_date, ["DAY_OF_WEEK", "DAY_NAME", "IS_WEEKEND"]).sort_values("DAY_OF_WEEK")
    hour_kpis = _agg_kpis(fact, ["CRS_DEP_HOUR"]).sort_values("CRS_DEP_HOUR")

    # 7. Delay Severity & Cancellation Reason Breakdown (Q17)
    sev_df = (
        fact.groupby("DELAY_SEVERITY", as_index=False)
        .agg(flight_count=("ARR_DELAY_MIN", "size"), avg_arr_delay_min=("ARR_DELAY_MIN", "mean"))
        .sort_values("flight_count", ascending=False)
    )
    sev_df["pct_of_total"] = (sev_df["flight_count"] * 100.0 / len(fact)).round(4)
    sev_df["avg_arr_delay_min"] = sev_df["avg_arr_delay_min"].round(4)

    canc_reasons = (
        fact[fact["IS_CANCELLED"] == 1]
        .groupby(["CANCELLATION_CODE", "CANCELLATION_REASON"], as_index=False)
        .size()
        .rename(columns={"size": "cancelled_flights"})
        .sort_values("cancelled_flights", ascending=False)
    )
    canc_reasons["pct_of_cancelled"] = (
        canc_reasons["cancelled_flights"] * 100.0 / canc_reasons["cancelled_flights"].sum()
    ).round(4)

    # Delay cause shares across 1,449,964 delayed (>=15m) flights
    cause_cols = [
        "CARRIER_DELAY_MIN",
        "WEATHER_DELAY_MIN",
        "NAS_DELAY_MIN",
        "SECURITY_DELAY_MIN",
        "LATE_AIRCRAFT_DELAY_MIN",
    ]
    cause_sums = {c: float(fact[c].fillna(0.0).sum()) for c in cause_cols}
    total_cause_min = sum(cause_sums.values())
    cause_breakdown = [
        {
            "cause": c.replace("_DELAY_MIN", ""),
            "total_minutes": round(val, 2),
            "share_pct": round(val * 100.0 / total_cause_min, 4) if total_cause_min else 0.0,
        }
        for c, val in sorted(cause_sums.items(), key=lambda x: x[1], reverse=True)
    ]

    results = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "min_route_flights_threshold": min_route_flights,
        "min_airport_flights_threshold": min_airport_flights,
        "overall_kpis": overall,
        "airline_performance": al_kpis.to_dict(orient="records"),
        "monthly_trends": monthly_kpis.to_dict(orient="records"),
        "december_2024_overall": {
            k: (int(v) if isinstance(v, (np.integer, int)) else float(v))
            for k, v in dec_overall.items()
        },
        "december_2024_airlines": dec_airline_kpis.to_dict(orient="records"),
        "top_15_origin_airports_by_delay": orig_qual.head(15).to_dict(orient="records"),
        "top_15_origin_airports_by_cancel_rate": orig_cancel_qual.head(15).to_dict(orient="records"),
        "top_15_dest_airports_by_delay": dest_qual.head(15).to_dict(orient="records"),
        "top_5_worst_routes": route_qual.head(5).to_dict(orient="records"),
        "top_10_worst_routes_min300": route_qual.head(10).to_dict(orient="records"),
        "top_5_worst_routes_min100": route_qual_100.head(5).to_dict(orient="records"),
        "top_5_worst_routes_min500": route_qual_500.head(5).to_dict(orient="records"),
        "day_of_week_patterns": dow_kpis.to_dict(orient="records"),
        "departure_hour_patterns": hour_kpis.to_dict(orient="records"),
        "delay_severity_breakdown": sev_df.replace({np.nan: None}).to_dict(orient="records"),
        "cancellation_reason_breakdown": canc_reasons.to_dict(orient="records"),
        "delay_cause_minutes_breakdown": cause_breakdown,
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_json = REPORTS_DIR / "kpi_results_2024.json"
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)

    # Generate 3 analytical figures for final report & insights
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    # Fig 1: Top 10 Worst Routes (min 300 flights)
    top10_r = route_qual.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    bars = ax.barh(top10_r["ROUTE_CODE"], top10_r["avg_arr_delay_min"], color="#C0392B")
    ax.set_xlabel("Average Arrival Delay (Minutes)")
    ax.set_title(f"Top 10 Worst-Performing U.S. Routes in 2024 (Min. {min_route_flights} Completed Flights)")
    for bar, (_, r) in zip(bars, top10_r.iterrows()):
        ax.text(
            bar.get_width() + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{r['avg_arr_delay_min']:.2f}m  (n={int(r['completed_flights']):,}, canc={r['cancel_rate_pct']:.1f}%)",
            va="center",
            fontsize=8.5,
        )
    ax.set_xlim(0, top10_r["avg_arr_delay_min"].max() * 1.48)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "kpi_01_top5_worst_routes.png", dpi=200)
    plt.close(fig)

    # Fig 2: Top 15 Origin & Destination Airports
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    o15 = orig_qual.head(15).iloc[::-1]
    d15 = dest_qual.head(15).iloc[::-1]
    axes[0].barh(o15["AIRPORT_CODE"] + " - " + o15["CITY_SHORT"], o15["avg_arr_delay_min"], color="#1B365D")
    axes[0].set_title(f"Top 15 Origin Airports by Avg Arrival Delay (n >= {min_airport_flights:,})")
    axes[0].set_xlabel("Average Arrival Delay (Minutes)")
    for idx, val in enumerate(o15["avg_arr_delay_min"]):
        axes[0].text(val + 0.25, idx, f"{val:.2f}m", va="center", fontsize=8)
    axes[0].set_xlim(0, o15["avg_arr_delay_min"].max() * 1.18)

    axes[1].barh(d15["AIRPORT_CODE"] + " - " + d15["CITY_SHORT"], d15["avg_arr_delay_min"], color="#D95F02")
    axes[1].set_title(f"Top 15 Destination Airports by Avg Arrival Delay (n >= {min_airport_flights:,})")
    axes[1].set_xlabel("Average Arrival Delay (Minutes)")
    for idx, val in enumerate(d15["avg_arr_delay_min"]):
        axes[1].text(val + 0.25, idx, f"{val:.2f}m", va="center", fontsize=8)
    axes[1].set_xlim(0, d15["avg_arr_delay_min"].max() * 1.18)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "kpi_02_airport_performance.png", dpi=200)
    plt.close(fig)

    # Fig 3: Delay Severity & Delay Cause Share
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    sev_order = ["Early (<0m)", "On Time (0-14m)", "Minor (15-44m)", "Moderate (45-119m)", "Severe (120m+)", "Not Applicable"]
    sev_plot = sev_df.set_index("DELAY_SEVERITY").reindex(sev_order).reset_index()
    sev_colors = ["#008080", "#4A7C59", "#E69F00", "#D95F02", "#C0392B", "#64748B"]
    axes[0].barh(sev_plot["DELAY_SEVERITY"][::-1], sev_plot["pct_of_total"][::-1], color=sev_colors[::-1])
    axes[0].set_xlabel("Share of All 7,079,061 Scheduled Flights (%)")
    axes[0].set_title("2024 Flight Distribution by Delay Severity Tier")
    for idx, (_, r) in enumerate(sev_plot[::-1].iterrows()):
        axes[0].text(r["pct_of_total"] + 0.8, idx, f"{r['pct_of_total']:.2f}% ({int(r['flight_count']):,})", va="center", fontsize=8.3)
    axes[0].set_xlim(0, sev_plot["pct_of_total"].max() * 1.38)

    cb_df = pd.DataFrame(cause_breakdown)
    axes[1].barh(cb_df["cause"][::-1], cb_df["share_pct"][::-1], color="#1B365D")
    axes[1].set_xlabel("Share of Total Attributed Delay Minutes (%)")
    axes[1].set_title("BTS Cause Attribution Among Delayed (>=15m) Flights")
    for idx, val in enumerate(cb_df["share_pct"][::-1]):
        axes[1].text(val + 0.6, idx, f"{val:.2f}%", va="center", fontsize=9)
    axes[1].set_xlim(0, cb_df["share_pct"].max() * 1.2)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "kpi_03_delay_severity.png", dpi=200)
    plt.close(fig)

    print(f"Saved KPI results to {out_json} and 3 KPI charts to {FIG_DIR}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2024 KPI metrics from cleaned Parquet.")
    parser.add_argument("--min-route-flights", type=int, default=300)
    parser.add_argument("--min-airport-flights", type=int, default=10_000)
    args = parser.parse_args()
    run_kpi_analysis(args.min_route_flights, args.min_airport_flights)
