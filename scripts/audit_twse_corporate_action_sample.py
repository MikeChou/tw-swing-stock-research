"""Audit real TWSE 2330 corporate-action factors against official daily prices.

This is a bounded source-validation job, not a certification of complete event
history. The exchange's TWT49U feed explicitly excludes some capital reductions.
"""
from __future__ import annotations
import json
from tw_swing.collector import fetch_json
from tw_swing.historical_prices import fetch_twse_monthly_history
from tw_swing.corporate_action_sources import parse_twse_exright_results
from tw_swing.corporate_actions import apply_backward_adjustment

EVENT_URL = "https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20231201&endDate=20240331&response=json"


def main():
    payload = fetch_json(EVENT_URL)
    events = [row for row in parse_twse_exright_results(payload) if row["symbol"] == "2330"]
    if not events:
        raise SystemExit("No TWSE 2330 official corporate-action events returned for requested period")

    months = sorted({event["effective_date"][:7] for event in events})
    prices = []
    for month in months:
        prices.extend(fetch_twse_monthly_history("2330", month))
    prices.sort(key=lambda row: row["trade_date"])

    audited = []
    for event in events:
        prior = [row for row in prices if row["trade_date"] < event["effective_date"]]
        if not prior:
            raise SystemExit(f"Missing prior daily price for event {event['effective_date']}")
        prior_row = prior[-1]
        market_close = float(prior_row["close"])
        official_previous = float(event["previous_close"])
        difference = abs(market_close - official_previous)
        if difference > 0.011:
            raise SystemExit(
                f"Previous-close mismatch {event['effective_date']}: "
                f"daily={market_close}, TWT49U={official_previous}"
            )
        audited.append({
            "market": "TWSE", "symbol": "2330",
            "effective_date": event["effective_date"],
            "previous_trade_date": prior_row["trade_date"],
            "daily_close": market_close,
            "official_previous_close": official_previous,
            "official_reference_price": event["reference_price"],
            "adjustment_factor": event["adjustment_factor"],
            "previous_close_difference": difference,
            "event_kind": event["event_kind"],
            "validation": "passed",
        })

    adjusted = apply_backward_adjustment(prices, events)
    summary = {
        "source": EVENT_URL,
        "symbol": "2330",
        "event_count": len(audited),
        "events": audited,
        "raw_price_rows": len(prices),
        "adjusted_price_rows": len(adjusted),
        "price_range": [prices[0]["trade_date"], prices[-1]["trade_date"]],
        "adjusted_rows_before_first_event": sum(
            row["adjustment_factor"] != 1.0 for row in adjusted
        ),
        "event_history_completeness": "not_certified",
        "limitations": [
            "TWT49U excludes capital reductions and stock splits in certain cases.",
            "This sample audit does not certify full corporate-action coverage.",
            "Do not use this output for full-market RS ranking."
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if any(row["validation"] != "passed" for row in audited):
        raise SystemExit("Corporate-action audit failed")


if __name__ == "__main__":
    main()
