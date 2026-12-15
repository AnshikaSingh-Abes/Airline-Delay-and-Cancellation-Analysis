"""
Phase 7: KPI Validation, SQL-Formula Parity & Official BTS/DOT Benchmark Tests.

Verifies:
  1. Exact reconciliation between Phase 2 chunked EDA metrics and Phase 7
     Parquet Star Schema KPI aggregations across all 15 airlines and 12 months.
  2. Official USDOT Air Travel Consumer Report (ATCR) benchmark verification
     for three reporting carriers (HA, WN, B6) plus system-wide Dec & Full-Year 2024.
  3. Oracle SQL compatibility check (no MySQL/SQL-Server syntax leaks).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EDA_PROFILE_PATH = PROJECT_ROOT / "reports" / "eda_profile_2024.json"
KPI_RESULTS_PATH = PROJECT_ROOT / "reports" / "kpi_results_2024.json"
SQL_DIR = PROJECT_ROOT / "sql"


def _load_json(path: Path) -> dict:
    if not path.exists():
        pytest.skip(f"Missing {path.name}")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def test_python_eda_and_star_schema_kpi_reconciliation() -> None:
    """Verify 100% reconciliation between raw EDA profiling and cleaned Star Schema KPIs."""
    eda = _load_json(EDA_PROFILE_PATH)
    kpi = _load_json(KPI_RESULTS_PATH)

    # Airline-level reconciliation across all 15 carriers
    kpi_airlines = {r["AIRLINE_CODE"]: r for r in kpi["airline_performance"]}
    assert len(kpi_airlines) == 15

    for code, eda_rec in eda["eda_aggregations"]["airline"].items():
        k_rec = kpi_airlines[code]
        assert k_rec["scheduled_flights"] == eda_rec["scheduled"]
        assert k_rec["cancelled_flights"] == eda_rec["cancelled"]
        assert k_rec["completed_flights"] == eda_rec["arr_delay_cnt"]
        assert abs(k_rec["cancel_rate_pct"] - eda_rec["cancel_rate_pct"]) < 1e-3
        assert abs(k_rec["avg_arr_delay_min"] - eda_rec["avg_arr_delay"]) < 1e-3
        assert abs(k_rec["ontime_rate_pct"] - eda_rec["ontime_rate_pct"]) < 1e-3

    # Monthly reconciliation across all 12 months
    kpi_months = {r["MONTH_NUM"]: r for r in kpi["monthly_trends"]}
    assert len(kpi_months) == 12
    for m_str, eda_m in eda["eda_aggregations"]["monthly"].items():
        km = kpi_months[int(m_str)]
        assert km["scheduled_flights"] == eda_m["scheduled"]
        assert km["cancelled_flights"] == eda_m["cancelled"]
        assert abs(km["avg_arr_delay_min"] - eda_m["avg_arr_delay"]) < 1e-3
        assert abs(km["ontime_rate_pct"] - eda_m["ontime_rate_pct"]) < 1e-3


def test_three_airline_official_dot_atcr_benchmark() -> None:
    """
    Reconcile December 2024 & Full-Year 2024 metrics against official USDOT
    Air Travel Consumer Report (ATCR) benchmarks for HA, WN, and B6.
    """
    kpi = _load_json(KPI_RESULTS_PATH)
    dec_air = {r["AIRLINE_CODE"]: r for r in kpi["december_2024_airlines"]}

    # Official DOT ATCR Dec 2024 Marketing Carrier On-Time Rates (scheduled denom)
    # HA, WN, B6 operate mainline without separate regional codeshare affiliates under their code
    benchmarks_dec = {
        "HA": 83.6,
        "WN": 79.9,
        "B6": 68.3,
    }
    for code, dot_ontime in benchmarks_dec.items():
        calc = dec_air[code]["ontime_rate_scheduled_denom_pct"]
        assert abs(calc - dot_ontime) < 0.15, f"{code} Dec 2024 mismatch: calc={calc}, DOT={dot_ontime}"

    # Southwest Dec 2024 official cancellation rate = 0.5%
    assert abs(dec_air["WN"]["cancel_rate_pct"] - 0.5) < 0.05

    # Full Year 2024 system-wide DOT ATCR: 78.10% on-time (marketing), 1.4% cancel
    overall = kpi["overall_kpis"]
    assert abs(overall["cancel_rate_pct"] - 1.4) < 0.1
    assert abs(overall["ontime_rate_scheduled_denom_pct"] - 78.10) < 0.3


def test_oracle_sql_syntax_purity() -> None:
    """Ensure SQL scripts contain Oracle SQL syntax (no MySQL LIMIT / IFNULL / SQL Server TOP)."""
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    assert len(sql_files) == 6

    forbidden_patterns = [
        (r"\bLIMIT\s+\d+", "MySQL/Postgres LIMIT clause found; use FETCH FIRST N ROWS ONLY"),
        (r"\bIFNULL\s*\(", "MySQL IFNULL() found; use Oracle NVL()"),
        (r"\bSELECT\s+TOP\s+\d+", "SQL Server SELECT TOP found; use FETCH FIRST"),
        (r"\bAUTO_INCREMENT\b", "MySQL AUTO_INCREMENT found"),
        (r"\bGETDATE\s*\(", "SQL Server GETDATE() found; use SYSDATE/SYSTIMESTAMP"),
    ]

    for sql_file in sql_files:
        text = sql_file.read_text(encoding="utf-8")
        # Strip SQL line comments before scanning
        code_only = "\n".join(
            line for line in text.splitlines() if not line.strip().startswith("--")
        )
        for pattern, msg in forbidden_patterns:
            assert not re.search(pattern, code_only, flags=re.IGNORECASE), f"{sql_file.name}: {msg}"
