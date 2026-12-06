"""Audit TWSE 2330 official corporate actions across a multi-year price history."""
from __future__ import annotations
import json
from tw_swing.collector import fetch_json
from tw_swing.historical_prices import fetch_twse_monthly_history
from tw_swing.corporate_action_sources import parse_twse_exright_results, parse_twse_capital_reduction_results, parse_twse_par_value_change_results
from tw_swing.corporate_actions import apply_backward_adjustment
from tw_swing.corporate_action_audit import collect_monthly_prices, audit_official_events, retry_transient

EVENT_URL = "https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20230601&endDate=20261206&response=json"
REDUCTION_URL = "https://www.twse.com.tw/rwd/zh/reducation/TWTAUU?startDate=20230601&endDate=20261206&response=json"
PAR_VALUE_URL = "https://www.twse.com.tw/rwd/zh/change/TWTB8U?startDate=20230601&endDate=20261206&response=json"
SYMBOL = "2330"
PRICE_START_MONTH = "2023-05"
PRICE_END_MONTH = "2026-12"


def main():
    payload = retry_transient(lambda: fetch_json(EVENT_URL))
    ex_right_events = [row for row in parse_twse_exright_results(payload)
                       if row["symbol"] == SYMBOL and row["effective_date"] >= "2023-06-01"]
    reduction_payload = retry_transient(lambda: fetch_json(REDUCTION_URL))
    reduction_events = [row for row in parse_twse_capital_reduction_results(reduction_payload)
                        if row["symbol"] == SYMBOL and row["effective_date"] >= "2023-06-01"]
    par_value_payload = retry_transient(lambda: fetch_json(PAR_VALUE_URL))
    par_value_events = [row for row in parse_twse_par_value_change_results(par_value_payload)
                        if row["symbol"] == SYMBOL and row["effective_date"] >= "2023-06-01"]
    events = ex_right_events + reduction_events + par_value_events
    prices = collect_monthly_prices(lambda symbol, month: retry_transient(
        lambda: fetch_twse_monthly_history(symbol, month)), SYMBOL,
                                    PRICE_START_MONTH, PRICE_END_MONTH)
    audited = audit_official_events(events, prices, SYMBOL, "TWSE")
    adjusted = apply_backward_adjustment(prices, events)
    summary = {
        "market": "TWSE", "symbol": SYMBOL,
        "event_sources": [EVENT_URL, REDUCTION_URL, PAR_VALUE_URL],
        "ex_right_event_count": len(ex_right_events),
        "capital_reduction_event_count": len(reduction_events),
        "par_value_change_event_count": len(par_value_events),
        "event_query_range": ["2023-06-01", "2026-12-06"],
        "price_month_range": [PRICE_START_MONTH, PRICE_END_MONTH],
        "event_count": len(audited), "events": audited,
        "raw_price_rows": len(prices), "adjusted_price_rows": len(adjusted),
        "price_range": [prices[0]["trade_date"], prices[-1]["trade_date"]],
        "monthly_coverage": len({row["source_period"] for row in prices}),
        "price_history": [{
            "trade_date": row["trade_date"], "raw_close": row["raw_close"],
            "adjustment_factor": row["adjustment_factor"],
            "adjusted_close": row["adjusted_close"],
        } for row in adjusted],
        "event_history_completeness": "not_certified",
        "limitations": [
            "TWSE TWT49U excludes certain capital reductions and stock splits.",
            "Special distributions, mergers and other nonstandard events require separate official-source reconciliation.",
            "This bounded 2330 history is not a certification for all historical periods or other securities.",
            "Do not enable full-market RS ranking from this sample audit alone."
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if len(audited) != len(events) or any(row["validation"] != "passed" for row in audited):
        raise SystemExit("TWSE 2330 corporate-action audit failed")


if __name__ == "__main__":
    main()
