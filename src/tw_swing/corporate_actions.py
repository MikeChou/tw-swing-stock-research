"""Corporate-action reference-price and backward-adjustment primitives.

Supports standard cash dividend, stock dividend and cash capital increase
events. Capital reductions, mergers, special distributions and nonstandard
exchange-determined reference prices are intentionally unsupported and must
block adjusted-price readiness until separately modeled.
"""
from __future__ import annotations

from datetime import date
from math import isfinite
from typing import Any


SUPPORTED_EVENT_TYPES = {"cash_dividend", "stock_dividend", "cash_capital_increase", "ex_right_dividend", "capital_reduction", "par_value_change"}


def _positive_or_zero(name: str, value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be numeric") from exc
    if not isfinite(number) or number < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return number


def calculate_ex_right_reference_price(
    previous_close: float,
    cash_dividend: float = 0.0,
    stock_dividend_ratio: float = 0.0,
    cash_increase_price: float = 0.0,
    cash_increase_ratio: float = 0.0,
) -> float:
    """Theoretical ex-right reference price before exchange tick-size rounding.

    Formula: (previous close - cash dividend + subscription price * ratio)
             / (1 + stock dividend ratio + cash increase ratio)
    Ratios are decimal fractions, e.g. 0.1 for 10%.
    """
    previous = _positive_or_zero("previous_close", previous_close)
    cash = _positive_or_zero("cash_dividend", cash_dividend)
    stock_ratio = _positive_or_zero("stock_dividend_ratio", stock_dividend_ratio)
    sub_price = _positive_or_zero("cash_increase_price", cash_increase_price)
    sub_ratio = _positive_or_zero("cash_increase_ratio", cash_increase_ratio)
    if previous <= 0:
        raise ValueError("previous_close must be greater than zero")
    if cash > previous:
        raise ValueError("cash_dividend cannot exceed previous_close")
    denominator = 1.0 + stock_ratio + sub_ratio
    reference = (previous - cash + sub_price * sub_ratio) / denominator
    if not isfinite(reference) or reference <= 0:
        raise ValueError("calculated reference price must be finite and positive")
    return reference


def calculate_backward_adjustment_factor(
    previous_close: float,
    reference_price: float,
) -> float:
    """Factor applied to all prices strictly before the ex-right date."""
    previous = _positive_or_zero("previous_close", previous_close)
    reference = _positive_or_zero("reference_price", reference_price)
    if previous <= 0 or reference <= 0:
        raise ValueError("prices must be greater than zero")
    return reference / previous


def apply_backward_adjustment(
    prices: list[dict],
    events: list[dict],
) -> list[dict]:
    """Return copied price rows with adjusted_close; never overwrite raw close.

    Each event requires effective_date, previous_close, reference_price and
    supported event_type. Factors apply only to trading dates before event date.
    """
    normalized_events = []
    for event in events:
        event_type = event.get("event_type")
        if event_type not in SUPPORTED_EVENT_TYPES:
            raise ValueError(f"unsupported corporate action: {event_type}")
        effective_date = event.get("effective_date")
        if not isinstance(effective_date, str):
            raise ValueError("event effective_date must be YYYY-MM-DD")
        try:
            date.fromisoformat(effective_date)
        except ValueError as exc:
            raise ValueError("event effective_date must be a real YYYY-MM-DD date") from exc
        factor = calculate_backward_adjustment_factor(
            event.get("previous_close"), event.get("reference_price")
        )
        normalized_events.append((effective_date, factor))
    result = []
    for row in prices:
        close = _positive_or_zero("close", row.get("close"))
        trade_date = row.get("trade_date")
        if not isinstance(trade_date, str):
            raise ValueError("price trade_date must be YYYY-MM-DD")
        try:
            date.fromisoformat(trade_date)
        except ValueError as exc:
            raise ValueError("price trade_date must be a real YYYY-MM-DD date") from exc
        if close <= 0:
            raise ValueError("close must be greater than zero")
        factor = 1.0
        for effective_date, event_factor in normalized_events:
            if trade_date < effective_date:
                factor *= event_factor
        updated = dict(row)
        updated["raw_close"] = close
        updated["adjustment_factor"] = factor
        updated["adjusted_close"] = close * factor
        updated["price_adjustment"] = "adjusted"
        result.append(updated)
    return result
