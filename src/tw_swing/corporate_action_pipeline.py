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
