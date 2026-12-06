"""Audit TPEx 3105 official corporate-action factors against historical prices."""
# The query window is intentionally broad to include every observed sample event.
from __future__ import annotations
import json
from tw_swing.collector import fetch_json
from tw_swing.historical_prices import fetch_tpex_monthly_history
from tw_swing.corporate_action_sources import parse_tpex_exright_results
from tw_swing.corporate_actions import apply_backward_adjustment

EVENT_URL = "https://www.tpex.org.tw/www/zh-tw/bulletin/exDailyQ?startDate=2023%2F01%2F01&endDate=2026%2F12%2F06&response=json"


def main():
    payload = fetch_json(EVENT_URL)
    events = [row for row in parse_tpex_exright_results(payload) if row["symbol"] == "3105"]
    if not events:
        raise SystemExit("No TPEx 3105 official corporate-action events returned")

    audited, prices = [], []
    for event in events:
        month = event["effective_date"][:7]
        month_rows = fetch_tpex_monthly_history("3105", month)
        prices.extend(month_rows)
        prior = [row for row in month_rows if row["trade_date"] < event["effective_date"]]
        if not prior:
            raise SystemExit(f"Missing prior TPEx 3105 daily price for {event['effective_date']}")
        prior_row = prior[-1]
        market_close = float(prior_row["close"])
        official_previous = float(event["previous_close"])
        difference = abs(market_close - official_previous)
        if difference > 0.011:
            raise SystemExit(
                f"Previous-close mismatch {event['effective_date']}: "
                f"daily={market_close}, TPEx={official_previous}"
            )
        audited.append({
            "market": "TPEx", "symbol": "3105",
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

    unique_prices = {row["trade_date"]: row for row in prices}
    ordered_prices = [unique_prices[key] for key in sorted(unique_prices)]
    adjusted = apply_backward_adjustment(ordered_prices, events)
    summary = {
        "source": EVENT_URL,
        "symbol": "3105",
        "event_count": len(audited),
        "events": audited,
        "raw_price_rows": len(ordered_prices),
        "adjusted_price_rows": len(adjusted),
        "price_range": [ordered_prices[0]["trade_date"], ordered_prices[-1]["trade_date"]],
        "adjusted_rows_before_first_event": sum(
            row["adjustment_factor"] != 1.0 for row in adjusted
        ),
        "event_history_completeness": "not_certified",
        "limitations": [
            "This audit covers only TPEx ex-right/ex-dividend calculation results.",
            "Capital-reduction and other special corporate-action sources require separate reconciliation.",
            "This sample does not certify full-market adjusted prices or RS readiness."
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
