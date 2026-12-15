"""
Phase 2: Generate Genuine EDA Charts from Full 2024 BTS Profiling Output.

Reads `reports/eda_profile_2024.json` and `data/raw/airline_lookup_2024.csv`,
and produces 5 high-resolution (200 DPI) exploratory charts in `reports/figures/`.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = PROJECT_ROOT / "reports" / "eda_profile_2024.json"
AIRLINE_LOOKUP_PATH = PROJECT_ROOT / "data" / "raw" / "airline_lookup_2024.csv"
FIG_DIR = PROJECT_ROOT / "reports" / "figures"

sns.set_theme(style="whitegrid", context="notebook")
PALETTE_NAVY = "#1B365D"
PALETTE_TEAL = "#008080"
PALETTE_CORAL = "#D95F02"
PALETTE_RED = "#C0392B"
PALETTE_SLATE = "#5C6B73"


def generate_eda_charts() -> list[Path]:
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"Missing {PROFILE_PATH}; run src/eda_profiling.py first.")
    if not AIRLINE_LOOKUP_PATH.exists():
        raise FileNotFoundError(f"Missing {AIRLINE_LOOKUP_PATH}.")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_PATH, "r", encoding="utf-8") as fh:
        prof = json.load(fh)
    airlines_df = pd.read_csv(AIRLINE_LOOKUP_PATH).set_index("Code")

    created: list[Path] = []

    # 1. Missing Values & Special Edge Cases Overview
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    null_items = [
        (k, v["null_pct"])
        for k, v in prof["null_summary"].items()
        if 0 < v["null_pct"] < 99.5
    ]
    null_df = pd.DataFrame(null_items, columns=["Column", "NullPct"]).sort_values(
        "NullPct", ascending=True
    )
    axes[0].barh(null_df["Column"], null_df["NullPct"], color=PALETTE_NAVY)
    axes[0].set_title("Null Percentage by Column (Excluding >99.5% Diversion Subfields)")
    axes[0].set_xlabel("Missing Share (%) of 7,079,061 Flights")
    for idx, val in enumerate(null_df["NullPct"]):
        axes[0].text(val + 0.8, idx, f"{val:.2f}%", va="center", fontsize=8)
    axes[0].set_xlim(0, max(null_df["NullPct"]) * 1.15)

    edge = prof["edge_cases"]
    cc_df = pd.DataFrame(
        [
            ("Weather (B)", edge["cancellation_codes"].get("B", 0)),
            ("Carrier (A)", edge["cancellation_codes"].get("A", 0)),
            ("NAS / ATC (C)", edge["cancellation_codes"].get("C", 0)),
            ("Security (D)", edge["cancellation_codes"].get("D", 0)),
        ],
        columns=["Reason", "Count"],
    )
    bars = axes[1].bar(cc_df["Reason"], cc_df["Count"], color=[PALETTE_CORAL, PALETTE_NAVY, PALETTE_TEAL, PALETTE_SLATE])
    axes[1].set_title("2024 Cancelled Flights by BTS Cancellation Code (n = 96,315)")
    axes[1].set_ylabel("Cancelled Flights")
    for bar, cnt in zip(bars, cc_df["Count"]):
        pct = cnt / edge["cancelled_total"] * 100
        axes[1].text(bar.get_x() + bar.get_width() / 2, cnt + 800, f"{cnt:,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=9)
    axes[1].set_ylim(0, max(cc_df["Count"]) * 1.18)

    fig.suptitle("BTS 2024 Raw Data Completeness & Cancellation Reasons", fontsize=13, fontweight="bold")
    fig.tight_layout()
    p1 = FIG_DIR / "eda_01_missingness_and_cancellations.png"
    fig.savefig(p1, dpi=200)
    plt.close(fig)
    created.append(p1)

    # 2. Monthly Volume, Cancellation Rate & Average Arrival Delay
    m_rows = []
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for m in range(1, 13):
        rec = prof["eda_aggregations"]["monthly"][str(m)]
        m_rows.append({"Month": m, "Label": month_labels[m - 1], **rec})
    mdf = pd.DataFrame(m_rows)

    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    axes[0].bar(mdf["Label"], mdf["scheduled"] / 1000.0, color="#DCE6F1", edgecolor=PALETTE_NAVY, label="Scheduled Flights (Thousands)")
    ax0_twin = axes[0].twinx()
    ax0_twin.plot(mdf["Label"], mdf["cancel_rate_pct"], color=PALETTE_RED, marker="o", linewidth=2.2, label="Cancellation Rate (%)")
    axes[0].set_ylabel("Scheduled Flights (Thousands)")
    ax0_twin.set_ylabel("Cancellation Rate (%)", color=PALETTE_RED)
    axes[0].set_title("Monthly Scheduled Flight Volume vs. Cancellation Rate (2024)")
    for i, r in mdf.iterrows():
        ax0_twin.text(i, r["cancel_rate_pct"] + 0.12, f"{r['cancel_rate_pct']:.2f}%", ha="center", fontsize=8.5, color=PALETTE_RED)

    colors_arr = [PALETTE_TEAL if v < 0 else PALETTE_CORAL for v in mdf["avg_arr_delay"]]
    axes[1].bar(mdf["Label"], mdf["avg_arr_delay"], color=colors_arr, label="Avg Arrival Delay (min)")
    axes[1].plot(mdf["Label"], mdf["avg_dep_delay"], color=PALETTE_NAVY, marker="s", linewidth=2.0, label="Avg Departure Delay (min)")
    axes[1].axhline(0, color="black", linewidth=0.8, linestyle="--")
    axes[1].set_ylabel("Average Delay (Minutes)")
    axes[1].set_title("Monthly Average Arrival & Departure Delay (Operated Flights)")
    axes[1].legend(loc="upper right")
    for i, r in mdf.iterrows():
        offset = 0.6 if r["avg_arr_delay"] >= 0 else -1.4
        axes[1].text(i, r["avg_arr_delay"] + offset, f"{r['avg_arr_delay']:.1f}m", ha="center", fontsize=8.5)

    fig.tight_layout()
    p2 = FIG_DIR / "eda_02_monthly_trends.png"
    fig.savefig(p2, dpi=200)
    plt.close(fig)
    created.append(p2)

    # 3. Airline Performance Comparison (15 Carriers)
    a_rows = []
    for code, rec in prof["eda_aggregations"]["airline"].items():
        name = airlines_df.loc[code, "AirlineName"] if code in airlines_df.index else code
        a_rows.append({"Code": code, "Airline": f"{name} ({code})", **rec})
    adf = pd.DataFrame(a_rows).sort_values("avg_arr_delay", ascending=True)

    fig, axes = plt.subplots(1, 2, figsize=(15, 6.5), sharey=True)
    bar_cols = [PALETTE_TEAL if v < 0 else (PALETTE_RED if v >= 10 else PALETTE_NAVY) for v in adf["avg_arr_delay"]]
    axes[0].barh(adf["Airline"], adf["avg_arr_delay"], color=bar_cols)
    axes[0].axvline(0, color="black", linewidth=0.8, linestyle="--")
    axes[0].set_title("Average Arrival Delay (Minutes)")
    axes[0].set_xlabel("Minutes (Negative = Early Arrival)")
    for idx, val in enumerate(adf["avg_arr_delay"]):
        x_pos = val + 0.3 if val >= 0 else val - 0.3
        ha = "left" if val >= 0 else "right"
        axes[0].text(x_pos, idx, f"{val:.2f}m", va="center", ha=ha, fontsize=8.5)
    axes[0].set_xlim(min(adf["avg_arr_delay"]) - 3.5, max(adf["avg_arr_delay"]) + 3.5)

    axes[1].barh(adf["Airline"], adf["cancel_rate_pct"], color=PALETTE_CORAL)
    axes[1].set_title("Cancellation Rate (% of Scheduled)")
    axes[1].set_xlabel("Cancellation Rate (%)")
    for idx, val in enumerate(adf["cancel_rate_pct"]):
        axes[1].text(val + 0.04, idx, f"{val:.2f}%", va="center", fontsize=8.5)
    axes[1].set_xlim(0, max(adf["cancel_rate_pct"]) * 1.2)

    fig.suptitle("2024 U.S. Reporting Carrier Performance (All 7,079,061 Flights)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    p3 = FIG_DIR / "eda_03_airline_comparison.png"
    fig.savefig(p3, dpi=200)
    plt.close(fig)
    created.append(p3)

    # 4. Day of Week & Scheduled Departure Hour Patterns
    dow_names = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
    ddf = pd.DataFrame([{"DOW": dow_names[int(k)], "Order": int(k), **v} for k, v in prof["eda_aggregations"]["day_of_week"].items()]).sort_values("Order")
    hdf = pd.DataFrame([{"Hour": int(k), **v} for k, v in prof["eda_aggregations"]["departure_hour"].items()]).sort_values("Hour")

    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    axes[0].bar(ddf["DOW"], ddf["avg_arr_delay"], color=PALETTE_NAVY)
    axes[0].set_title("Average Arrival Delay by Day of Week (2024)")
    axes[0].set_ylabel("Average Arrival Delay (Minutes)")
    for i, r in enumerate(ddf.itertuples()):
        axes[0].text(i, r.avg_arr_delay + 0.2, f"{r.avg_arr_delay:.2f}m", ha="center", fontsize=8.5)
    axes[0].set_ylim(0, max(ddf["avg_arr_delay"]) * 1.18)

    axes[1].plot(hdf["Hour"], hdf["avg_arr_delay"], marker="o", color=PALETTE_CORAL, linewidth=2.2, label="Avg Arrival Delay")
    axes[1].plot(hdf["Hour"], hdf["avg_dep_delay"], marker="s", color=PALETTE_NAVY, linewidth=2.0, label="Avg Departure Delay")
    axes[1].axhline(0, color="black", linewidth=0.8, linestyle="--")
    axes[1].set_xticks(range(0, 24, 2))
    axes[1].set_xlabel("Scheduled Local Departure Hour (00–23)")
    axes[1].set_ylabel("Average Delay (Minutes)")
    axes[1].set_title("Delay Escalation Across Scheduled Departure Hour")
    axes[1].legend()

    fig.tight_layout()
    p4 = FIG_DIR / "eda_04_temporal_patterns.png"
    fig.savefig(p4, dpi=200)
    plt.close(fig)
    created.append(p4)

    # 5. Numerical Quantile Profile & Delay Cause Means
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    dep_q = prof["numerical_distributions"]["DepDelay"]["quantiles"]
    arr_q = prof["numerical_distributions"]["ArrDelay"]["quantiles"]
    q_keys = ["p1", "p5", "p25", "p50", "p75", "p95"]
    x = np.arange(len(q_keys))
    w = 0.36
    axes[0].bar(x - w / 2, [dep_q[k] for k in q_keys], width=w, color=PALETTE_NAVY, label="DepDelay (min)")
    axes[0].bar(x + w / 2, [arr_q[k] for k in q_keys], width=w, color=PALETTE_TEAL, label="ArrDelay (min)")
    axes[0].axhline(0, color="black", linewidth=0.8, linestyle="--")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([k.upper() for k in q_keys])
    axes[0].set_ylabel("Minutes (Negative = Early)")
    axes[0].set_title("Exact Percentile Profile: Departure vs. Arrival Delay")
    axes[0].legend()

    causes = ["LateAircraftDelay", "CarrierDelay", "NASDelay", "WeatherDelay", "SecurityDelay"]
    cause_means = [prof["numerical_distributions"][c]["mean"] for c in causes]
    cause_labels = ["Late Aircraft", "Carrier", "NAS / ATC", "Weather", "Security"]
    axes[1].barh(cause_labels[::-1], cause_means[::-1], color=PALETTE_CORAL)
    axes[1].set_xlabel("Mean Delay Minutes (Among 1,449,964 Delayed >=15m Flights)")
    axes[1].set_title("Average Delay Attribution per Delayed Flight (>=15 min)")
    for idx, val in enumerate(cause_means[::-1]):
        axes[1].text(val + 0.5, idx, f"{val:.2f}m", va="center", fontsize=9)
    axes[1].set_xlim(0, max(cause_means) * 1.2)

    fig.tight_layout()
    p5 = FIG_DIR / "eda_05_delay_quantiles_and_causes.png"
    fig.savefig(p5, dpi=200)
    plt.close(fig)
    created.append(p5)

    print(f"Generated {len(created)} EDA charts in {FIG_DIR}")
    return created


if __name__ == "__main__":
    generate_eda_charts()
