"""Backfill 61+ exact benchmark sessions derived from active sample-stock calendars."""
from __future__ import annotations
import json
from pathlib import Path

from tw_swing.historical_prices import fetch_twse_monthly_history, fetch_tpex_monthly_history
from tw_swing.corporate_action_audit import collect_monthly_prices, retry_transient
from tw_swing.index_backfill import backfill_indices_for_dates
from tw_swing.index_store import IndexHistoryStore

START_MONTH = "2026-09"
END_MONTH = "2026-12"
MIN_SESSIONS = 61


def _history(fetcher, symbol):
    return collect_monthly_prices(
        lambda code, month: retry_transient(lambda: fetcher(code, month)),
        symbol, START_MONTH, END_MONTH, pause_seconds=0.25,
    )


def main():
    histories = {
        "TWSE": _history(fetch_twse_monthly_history, "2330"),
        "TPEx": _history(fetch_tpex_monthly_history, "3105"),
    }
    dates_by_market = {
        market: [row["trade_date"] for row in rows]
        for market, rows in histories.items()
    }
    for market, dates in dates_by_market.items():
        if len(dates) < MIN_SESSIONS:
            raise SystemExit(f"{market} sample calendar has only {len(dates)} sessions; need {MIN_SESSIONS}")

    Path("artifacts").mkdir(exist_ok=True)
    result = backfill_indices_for_dates(
        dates_by_market,
        "artifacts/sample_benchmark_history.sqlite",
        "artifacts/sample_benchmark_checkpoint.json",
        retries=3,
        delay_seconds=1.0,
    )
    store = IndexHistoryStore("artifacts/sample_benchmark_history.sqlite")
    benchmark_checks = {}
    for market, expected_dates in dates_by_market.items():
        index_code = "TAIEX" if market == "TWSE" else "OTC_INDEX"
        series = store.get_series(market, index_code, "total_return",
                                  expected_dates[0], expected_dates[-1])
        actual_dates = [row["trade_date"] for row in series]
        missing = sorted(set(expected_dates) - set(actual_dates))
        unexpected = sorted(set(actual_dates) - set(expected_dates))
        benchmark_checks[market] = {
            "index_code": index_code,
            "expected_sessions": len(expected_dates),
            "actual_total_return_index_sessions": len(actual_dates),
            "missing_dates": missing,
            "unexpected_dates": unexpected,
            "date_range": [expected_dates[0], expected_dates[-1]],
            "validation": "passed" if not missing and not unexpected else "failed",
        }
        if missing or unexpected or len(actual_dates) < MIN_SESSIONS:
            raise SystemExit(f"{market} benchmark session coverage failed: missing={missing[:5]} unexpected={unexpected[:5]}")

    common = sorted(set(dates_by_market["TWSE"]).intersection(dates_by_market["TPEx"]))
    report = {
        "price_month_range": [START_MONTH, END_MONTH],
        "minimum_required_sessions": MIN_SESSIONS,
        "session_calendar_sources": {"TWSE": "TWSE 2330 official daily history",
                                     "TPEx": "TPEx 3105 official daily history"},
        "benchmark_checks": benchmark_checks,
        "common_market_sessions": len(common),
        "common_date_range": [common[0], common[-1]] if common else None,
        "backfill_counts": result["counts"],
        "backfill_errors": result["errors"],
        "index_coverage": result["coverage"],
        "history_status": "bounded_sample_verified_not_global_calendar_certification",
    }
    Path("artifacts/sample_benchmark_history_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if result["counts"]["failed"]:
        raise SystemExit("benchmark index backfill contains failed sessions")


if __name__ == "__main__":
    main()
