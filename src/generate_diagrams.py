"""
Phase 5: Generate Professional ER Diagram and Star Schema Diagram.

Produces:
  - docs/er_diagram.png
  - docs/star_schema.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_ROOT / "docs"


def draw_entity_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    fields: list[str],
    header_color: str = "#1B365D",
    body_color: str = "#F7F9FC",
    border_color: str = "#1B365D",
) -> None:
    """Draw a clean database entity / Star Schema table card."""
    # Main card
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=body_color,
        edgecolor=border_color,
        linewidth=1.8,
        zorder=2,
    )
    ax.add_patch(box)

    # Header bar
    hdr_h = 0.58
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=header_color,
        edgecolor=border_color,
        linewidth=1.6,
        zorder=3,
    )
    ax.add_patch(hdr)

    ax.text(
        x + w / 2,
        y + h - 0.22,
        title,
        ha="center",
        va="center",
        color="white",
        fontsize=10.5,
        fontweight="bold",
        family="monospace",
        zorder=4,
    )
    ax.text(
        x + w / 2,
        y + h - 0.44,
        subtitle,
        ha="center",
        va="center",
        color="#DCE6F1",
        fontsize=7.8,
        zorder=4,
    )

    # Field lines
    top_y = y + h - hdr_h - 0.16
    line_step = (h - hdr_h - 0.26) / max(len(fields), 1)
    for idx, line in enumerate(fields):
        fy = top_y - idx * line_step
        weight = "bold" if line.startswith("PK ") or line.startswith("FK ") else "normal"
        col = "#8B0000" if line.startswith("PK ") else ("#0B5394" if line.startswith("FK ") else "#222222")
        ax.text(
            x + 0.14,
            fy,
            line,
            ha="left",
            va="top",
            fontsize=7.7,
            fontweight=weight,
            color=col,
            family="monospace",
            zorder=4,
        )


def connect_boxes(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "1 : N",
    color: str = "#3B4D61",
    rad: float = 0.0,
    lx_offset: float = 0.0,
    ly_offset: float = 0.0,
) -> None:
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.6,head_width=0.35",
            color=color,
            lw=1.7,
            connectionstyle=f"arc3,rad={rad}",
        ),
        zorder=1,
    )
    mx = (x1 + x2) / 2 + lx_offset
    my = (y1 + y2) / 2 + ly_offset
    ax.text(
        mx,
        my,
        label,
        fontsize=7.8,
        fontweight="bold",
        color=color,
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=color, lw=0.8),
        zorder=5,
    )


def build_star_schema_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(16, 10.5))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 10.5)
    ax.axis("off")

    ax.text(
        8.0,
        10.12,
        "Star Schema Architecture — Airline Delay & Cancellation Warehouse (Oracle SQL / Power BI)",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#1B365D",
    )
    ax.text(
        8.0,
        9.78,
        "Fact Grain: 1 Scheduled Flight Leg (7,079,061 BTS 2024 Flights)  |  Role-Playing DIM_AIRPORT (Origin & Destination)",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#4A5568",
    )

    # Central FACT_FLIGHTS
    draw_entity_box(
        ax,
        5.2,
        2.3,
        5.6,
        6.8,
        "FACT_FLIGHTS",
        "Grain: 1 Scheduled Flight Leg (7,079,061 rows)",
        [
            "PK FLIGHT_KEY          NUMBER(12)",
            "FK DATE_KEY            NUMBER(8)",
            "FK AIRLINE_KEY         NUMBER(5)",
            "FK ORIGIN_AIRPORT_KEY  NUMBER(6)",
            "FK DEST_AIRPORT_KEY    NUMBER(6)",
            "FK ROUTE_KEY           NUMBER(8)",
            "   FLIGHT_DATE         DATE",
            "   FLIGHT_NUMBER       VARCHAR2(10)",
            "   TAIL_NUMBER         VARCHAR2(15)",
            "   CRS_DEP_TIME_HHMM   VARCHAR2(4)",
            "   CRS_DEP_HOUR        NUMBER(2) [0..23]",
            "   DEP_TIME_HHMM       VARCHAR2(4)",
            "   ARR_TIME_HHMM       VARCHAR2(4)",
            "   DEP_DELAY_MIN       NUMBER(8,2) [+/-]",
            "   ARR_DELAY_MIN       NUMBER(8,2) [+/-]",
            "   IS_ON_TIME          NUMBER(1) [Arr<15]",
            "   IS_CANCELLED        NUMBER(1)",
            "   CANCELLATION_CODE   VARCHAR2(2) [A-D]",
            "   IS_DIVERTED         NUMBER(1)",
            "   FLIGHT_STATUS       VARCHAR2(20)",
            "   DELAY_SEVERITY      VARCHAR2(25)",
            "   DISTANCE_MILES      NUMBER(8,2)",
            "   CARRIER/WEATHER/NAS/SEC/LATE_MIN",
        ],
        header_color="#1B365D",
        body_color="#F0F5FA",
        border_color="#1B365D",
    )

    # Top-Left: DIM_DATE
    draw_entity_box(
        ax,
        0.4,
        5.9,
        4.0,
        3.2,
        "DIM_DATE",
        "366 Calendar Days (2024)",
        [
            "PK DATE_KEY       NUMBER(8)",
            "   FLIGHT_DATE    DATE (UQ)",
            "   YEAR_NUM       NUMBER(4)",
            "   QUARTER_NUM    NUMBER(1)",
            "   MONTH_NUM      NUMBER(2)",
            "   MONTH_NAME     VARCHAR2(15)",
            "   DAY_OF_WEEK    NUMBER(1)",
            "   DAY_NAME       VARCHAR2(10)",
            "   IS_WEEKEND     NUMBER(1)",
        ],
        header_color="#006D77",
        body_color="#F4FAFA",
        border_color="#006D77",
    )

    # Bottom-Left: DIM_AIRLINE
    draw_entity_box(
        ax,
        0.4,
        1.5,
        4.0,
        3.2,
        "DIM_AIRLINE",
        "15 Reporting Carriers (2024)",
        [
            "PK AIRLINE_KEY    NUMBER(5)",
            "   AIRLINE_CODE   VARCHAR2(10) (UQ)",
            "   DOT_AIRLINE_ID NUMBER(10) (UQ)",
            "   IATA_CODE      VARCHAR2(10)",
            "   AIRLINE_NAME   VARCHAR2(100)",
            "   CARRIER_GROUP  VARCHAR2(40)",
        ],
        header_color="#006D77",
        body_color="#F4FAFA",
        border_color="#006D77",
    )

    # Top-Right: DIM_AIRPORT
    draw_entity_box(
        ax,
        11.6,
        5.6,
        4.0,
        3.5,
        "DIM_AIRPORT",
        "348 Airports (Role-Playing)",
        [
            "PK AIRPORT_KEY    NUMBER(6)",
            "   AIRPORT_CODE   VARCHAR2(10) (UQ)",
            "   DOT_AIRPORT_ID NUMBER(10)",
            "   CITY_NAME      VARCHAR2(100)",
            "   CITY_SHORT     VARCHAR2(60)",
            "   STATE_CODE     VARCHAR2(5)",
            "   STATE_NAME     VARCHAR2(60)",
            "   WAC_CODE       NUMBER(5)",
        ],
        header_color="#8C3B00",
        body_color="#FDF8F4",
        border_color="#8C3B00",
    )

    # Bottom-Right: DIM_ROUTE
    draw_entity_box(
        ax,
        11.6,
        1.3,
        4.0,
        3.4,
        "DIM_ROUTE",
        "6,805 Directed Airport Pairs",
        [
            "PK ROUTE_KEY           NUMBER(8)",
            "   ROUTE_CODE          VARCHAR2(25)",
            "FK ORIGIN_AIRPORT_KEY  NUMBER(6)",
            "FK DEST_AIRPORT_KEY    NUMBER(6)",
            "   ORIGIN_CODE         VARCHAR2(10)",
            "   DEST_CODE           VARCHAR2(10)",
            "   DISTANCE_MILES      NUMBER(8,2)",
            "   DISTANCE_GROUP      NUMBER(2)",
        ],
        header_color="#006D77",
        body_color="#F4FAFA",
        border_color="#006D77",
    )

    # Connectors (1:N from Dim to Fact)
    connect_boxes(ax, 4.4, 7.5, 5.2, 7.5, "1 : N\nDATE_KEY", color="#006D77")
    connect_boxes(ax, 4.4, 3.2, 5.2, 4.5, "1 : N\nAIRLINE_KEY", color="#006D77")
    connect_boxes(ax, 11.6, 7.7, 10.8, 7.7, "1 : N (Active)\nORIGIN_AIRPORT_KEY", color="#8C3B00", ly_offset=0.35)
    connect_boxes(ax, 11.6, 6.4, 10.8, 6.4, "1 : N (Role-Play)\nDEST_AIRPORT_KEY", color="#B45309", ly_offset=-0.38)
    connect_boxes(ax, 11.6, 2.8, 10.8, 4.2, "1 : N\nROUTE_KEY", color="#006D77")

    # Footer note
    ax.text(
        8.0,
        0.55,
        "Note: In Power BI, ORIGIN_AIRPORT_KEY is the active relationship to DIM_AIRPORT and DEST_AIRPORT_KEY is an inactive\n"
        "relationship activated via USERELATIONSHIP() in destination DAX measures (or via a dedicated Dest Airport view/table).",
        ha="center",
        va="center",
        fontsize=8.6,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1"),
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def build_er_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(15.5, 9.8))
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 9.8)
    ax.axis("off")

    ax.text(
        7.75,
        9.42,
        "Entity-Relationship (ER) Diagram — Oracle Relational Data Warehouse",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color="#1B365D",
    )
    ax.text(
        7.75,
        9.08,
        "Normalized Entities, Surrogate Keys, Referential Integrity Constraints & Cardinalities",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#4A5568",
    )

    draw_entity_box(
        ax,
        0.5,
        5.5,
        3.8,
        2.9,
        "DIM_DATE",
        "PK: DATE_KEY | UQ: FLIGHT_DATE",
        [
            "PK DATE_KEY     NUMBER(8)",
            "   FLIGHT_DATE  DATE",
            "   YEAR_NUM     NUMBER(4)",
            "   QUARTER_NUM  NUMBER(1)",
            "   MONTH_NUM    NUMBER(2)",
            "   DAY_OF_WEEK  NUMBER(1)",
            "   IS_WEEKEND   NUMBER(1)",
        ],
        header_color="#1E40AF",
        border_color="#1E40AF",
    )

    draw_entity_box(
        ax,
        0.5,
        1.2,
        3.8,
        3.0,
        "DIM_AIRLINE",
        "PK: AIRLINE_KEY | UQ: AIRLINE_CODE",
        [
            "PK AIRLINE_KEY    NUMBER(5)",
            "   AIRLINE_CODE   VARCHAR2(10)",
            "   DOT_AIRLINE_ID NUMBER(10)",
            "   IATA_CODE      VARCHAR2(10)",
            "   AIRLINE_NAME   VARCHAR2(100)",
            "   CARRIER_GROUP  VARCHAR2(40)",
        ],
        header_color="#1E40AF",
        border_color="#1E40AF",
    )

    draw_entity_box(
        ax,
        11.2,
        5.3,
        3.8,
        3.1,
        "DIM_AIRPORT",
        "PK: AIRPORT_KEY | UQ: AIRPORT_CODE",
        [
            "PK AIRPORT_KEY    NUMBER(6)",
            "   AIRPORT_CODE   VARCHAR2(10)",
            "   DOT_AIRPORT_ID NUMBER(10)",
            "   CITY_NAME      VARCHAR2(100)",
            "   STATE_CODE     VARCHAR2(5)",
            "   STATE_NAME     VARCHAR2(60)",
            "   WAC_CODE       NUMBER(5)",
        ],
        header_color="#0F766E",
        border_color="#0F766E",
    )

    draw_entity_box(
        ax,
        11.2,
        1.1,
        3.8,
        3.1,
        "DIM_ROUTE",
        "PK: ROUTE_KEY | FKs -> DIM_AIRPORT",
        [
            "PK ROUTE_KEY           NUMBER(8)",
            "   ROUTE_CODE          VARCHAR2(25)",
            "FK ORIGIN_AIRPORT_KEY  NUMBER(6)",
            "FK DEST_AIRPORT_KEY    NUMBER(6)",
            "   ORIGIN_CODE         VARCHAR2(10)",
            "   DEST_CODE           VARCHAR2(10)",
            "   DISTANCE_MILES      NUMBER(8,2)",
        ],
        header_color="#0F766E",
        border_color="#0F766E",
    )

    draw_entity_box(
        ax,
        5.35,
        1.2,
        4.8,
        7.2,
        "FACT_FLIGHTS",
        "PK: FLIGHT_KEY | 5 Foreign Keys",
        [
            "PK FLIGHT_KEY              NUMBER(12)",
            "FK DATE_KEY                NUMBER(8)",
            "FK AIRLINE_KEY             NUMBER(5)",
            "FK ORIGIN_AIRPORT_KEY      NUMBER(6)",
            "FK DEST_AIRPORT_KEY        NUMBER(6)",
            "FK ROUTE_KEY               NUMBER(8)",
            "   FLIGHT_DATE             DATE",
            "   FLIGHT_NUMBER           VARCHAR2(10)",
            "   TAIL_NUMBER             VARCHAR2(15)",
            "   CRS_DEP_TIME_HHMM       VARCHAR2(4)",
            "   CRS_DEP_HOUR            NUMBER(2)",
            "   DEP_TIME_HHMM           VARCHAR2(4)",
            "   ARR_TIME_HHMM           VARCHAR2(4)",
            "   DEP_DELAY_MIN           NUMBER(8,2)",
            "   ARR_DELAY_MIN           NUMBER(8,2)",
            "   IS_ON_TIME              NUMBER(1)",
            "   IS_CANCELLED            NUMBER(1)",
            "   CANCELLATION_CODE       VARCHAR2(2)",
            "   IS_DIVERTED             NUMBER(1)",
            "   FLIGHT_STATUS           VARCHAR2(20)",
            "   DELAY_SEVERITY          VARCHAR2(25)",
            "   CARRIER..LATE_DELAY_MIN NUMBER(8,2)",
        ],
        header_color="#1B365D",
        body_color="#F0F5FA",
        border_color="#1B365D",
    )

    # Relationships
    connect_boxes(ax, 4.3, 7.0, 5.35, 7.0, "1 : N", color="#1E40AF")
    connect_boxes(ax, 4.3, 2.7, 5.35, 4.2, "1 : N", color="#1E40AF")
    connect_boxes(ax, 11.2, 7.4, 10.15, 7.4, "1 : N (Origin)", color="#0F766E", ly_offset=0.28)
    connect_boxes(ax, 11.2, 6.2, 10.15, 6.2, "1 : N (Dest)", color="#0F766E", ly_offset=-0.28)
    connect_boxes(ax, 11.2, 2.5, 10.15, 3.8, "1 : N", color="#0F766E")
    # ER Airport -> Route normalized links
    connect_boxes(ax, 12.5, 5.3, 12.5, 4.2, "1:N Orig", color="#B45309", lx_offset=-0.52)
    connect_boxes(ax, 13.8, 5.3, 13.8, 4.2, "1:N Dest", color="#B45309", lx_offset=0.52)

    fig.tight_layout()
    fig.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    build_star_schema_diagram(DOCS_DIR / "star_schema.png")
    build_er_diagram(DOCS_DIR / "er_diagram.png")
    print("Generated docs/star_schema.png and docs/er_diagram.png")


if __name__ == "__main__":
    main()
