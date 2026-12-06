"""Bridge official corporate-action parsers, price history and audit storage."""
from __future__ import annotations

from .corporate_actions import calculate_ex_right_reference_price, calculate_backward_adjustment_factor


def hydrate_tpex_scheduled_events(events: list[dict], historical_price_store) -> list[dict]:
    """Resolve TPEx schedule events with the last available pre-event close.

    Only standard dividend/capital-increase events are calculable here.
    Unsupported event kinds remain unresolved and must not enter adjusted prices.
    """
    hydrated = []
    for source_event in events:
        event = dict(source_event)
        if event.get("market") != "TPEx":
            raise ValueError("hydrate_tpex_scheduled_events accepts TPEx events only")
        if event.get("previous_close") is not None or event.get("reference_price") is not None:
            raise ValueError("scheduled event must not arrive with prefilled prices")
        history = historical_price_store.get_history(
            "TPEx", str(event["symbol"]), end_date=event["effective_date"]
        )
        prior_rows = [row for row in history if row["trade_date"] < event["effective_date"]]
        if not prior_rows:
            event["resolution_status"] = "blocked_missing_previous_close"
            hydrated.append(event)
            continue
        previous_close = float(prior_rows[-1]["close"])
        try:
            reference = calculate_ex_right_reference_price(
                previous_close=previous_close,
                cash_dividend=event.get("cash_dividend") or 0.0,
                stock_dividend_ratio=event.get("stock_dividend_ratio") or 0.0,
                cash_increase_price=event.get("cash_increase_price") or 0.0,
                cash_increase_ratio=event.get("cash_increase_ratio") or 0.0,
            )
            factor = calculate_backward_adjustment_factor(previous_close, reference)
        except ValueError as exc:
            event["resolution_status"] = "blocked_calculation"
            event["resolution_error"] = str(exc)
        else:
            event.update({
                "previous_close": previous_close,
                "reference_price": reference,
                "adjustment_factor": factor,
                "resolution_status": "theoretical_pending_official_crosscheck",
                "previous_close_date": prior_rows[-1]["trade_date"],
            })
        hydrated.append(event)
    return hydrated


def persist_parsed_events(corporate_action_store, events: list[dict]) -> dict:
    """Persist normalized events with their untouched source record as raw evidence."""
    items = []
    for event in events:
        raw = event.get("raw_source_record")
        if raw is None:
            raise ValueError("parsed event is missing raw_source_record")
        items.append({"event": event, "raw_payload": raw})
    return corporate_action_store.insert_events(items)


def build_official_adjusted_history(prices: list[dict], corporate_action_store,
                                    market: str, symbol: str) -> list[dict]:
    """Build a backward-adjusted view using official-result events only.

    Scheduled/theoretical events are deliberately excluded. This function
    does not certify event-history completeness; callers must separately
    verify the exchange event archive covers the full price interval.
    """
    from .corporate_actions import apply_backward_adjustment

    if market not in {"TWSE", "TPEx"}:
        raise ValueError(f"unsupported market: {market}")
    records = corporate_action_store.get_events(market=market, symbol=str(symbol))
    if not records:
        raise ValueError("no corporate-action records available; adjusted history is not certified")
    unsupported = [row for row in records
                   if row["event_type"] not in {"cash_dividend", "stock_dividend",
                                                "cash_capital_increase", "ex_right_dividend", "capital_reduction", "par_value_change"}]
    if unsupported:
        raise ValueError("unsupported corporate-action event blocks adjusted history")
    official = [row for row in records
                if row["source_record_type"] == "official_daily_result"
                and row.get("previous_close") is not None
                and row.get("reference_price") is not None]
    scheduled = [row for row in records
                 if row["source_record_type"] != "official_daily_result"]
    if not official:
        raise ValueError("no verified official-result adjustment factors available")
    normalized = [{
        "event_type": row["event_type"],
        "effective_date": row["effective_date"],
        "previous_close": row["previous_close"],
        "reference_price": row["reference_price"],
    } for row in official]
    adjusted = apply_backward_adjustment(prices, normalized)
    for row in adjusted:
        row["adjustment_source"] = "official_exchange_reference_price"
        row["adjustment_event_count"] = len(official)
        row["excluded_schedule_event_count"] = len(scheduled)
        row["event_history_completeness"] = "not_certified"
    return adjusted
