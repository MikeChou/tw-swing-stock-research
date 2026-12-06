"""Reusable validation helpers for bounded official corporate-action history audits."""
from __future__ import annotations

from datetime import date


def iter_months(start_month: str, end_month: str) -> list[str]:
    """Return inclusive YYYY-MM months, validating calendar bounds."""
    def parse(value: str) -> tuple[int, int]:
        if not isinstance(value, str) or len(value) != 7 or value[4] != "-":
            raise ValueError("month must use YYYY-MM")
        try:
            parsed = date.fromisoformat(value + "-01")
        except ValueError as exc:
            raise ValueError(f"invalid month: {value}") from exc
        if parsed.isoformat() != value + "-01":
            raise ValueError(f"invalid month: {value}")
        return parsed.year, parsed.month

    year, month = parse(start_month)
    end_year, end_month_num = parse(end_month)
    if (year, month) > (end_year, end_month_num):
        raise ValueError("start_month must not be after end_month")
    result = []
    while (year, month) <= (end_year, end_month_num):
        result.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year += 1
            month = 1
    return result


def collect_monthly_prices(fetch_month, symbol: str, start_month: str,
                           end_month: str, pause_seconds: float = 0.15) -> list[dict]:
    """Fetch every month in a requested interval; fail closed on gaps/duplicates."""
    import time

    rows_by_date = {}
    months = iter_months(start_month, end_month)
    for month in months:
        month_rows = fetch_month(str(symbol), month)
        if not month_rows:
            raise ValueError(f"no historical price rows for {symbol} in {month}")
        for row in month_rows:
            day = row.get("trade_date")
            if not isinstance(day, str) or day[:7] != month:
                raise ValueError(f"historical row outside requested month {month}: {day!r}")
            if row.get("close") is None or float(row["close"]) <= 0:
                raise ValueError(f"invalid raw close for {symbol} on {day}")
            if day in rows_by_date:
                raise ValueError(f"duplicate historical price date for {symbol}: {day}")
            rows_by_date[day] = row
        if pause_seconds > 0:
            time.sleep(pause_seconds)
    return [rows_by_date[day] for day in sorted(rows_by_date)]


def audit_official_events(events: list[dict], prices: list[dict],
                          symbol: str, market: str, tolerance: float = 0.011) -> list[dict]:
    """Cross-check every official event's previous close against daily history."""
    if not events:
        raise ValueError(f"no official corporate-action events for {market} {symbol}")
    if not prices:
        raise ValueError(f"no historical prices for {market} {symbol}")
    ordered = sorted(prices, key=lambda row: row["trade_date"])
    audited = []
    seen = set()
    for event in sorted(events, key=lambda row: row["effective_date"]):
        if event.get("market") != market or str(event.get("symbol")) != str(symbol):
            raise ValueError("event market/symbol mismatch")
        event_date = event["effective_date"]
        event_key = (event.get("event_type"), event_date)
        if event_key in seen:
            raise ValueError(f"duplicate official event for {symbol}: {event_key}")
        seen.add(event_key)
        prior = [row for row in ordered if row["trade_date"] < event_date]
        if not prior:
            raise ValueError(f"missing prior daily price for event {event_date}")
        prior_row = prior[-1]
        daily_close = float(prior_row["close"])
        official_previous = float(event["previous_close"])
        reference = float(event["reference_price"])
        if daily_close <= 0 or official_previous <= 0 or reference <= 0:
            raise ValueError(f"non-positive official event price for {event_date}")
        difference = abs(daily_close - official_previous)
        if difference > tolerance:
            raise ValueError(
                f"previous-close mismatch {event_date}: daily={daily_close}, "
                f"official={official_previous}, difference={difference}"
            )
        audited.append({
            "market": market, "symbol": str(symbol),
            "effective_date": event_date,
            "previous_trade_date": prior_row["trade_date"],
            "daily_close": daily_close,
            "official_previous_close": official_previous,
            "official_reference_price": reference,
            "adjustment_factor": reference / official_previous,
            "previous_close_difference": difference,
            "event_kind": event.get("event_kind", ""),
            "validation": "passed",
        })
    return audited


def retry_transient(operation, attempts: int = 3, delay_seconds: float = 2.0,
                    sleep=None):
    """Retry transient network/transport failures; never hide schema or data errors."""
    import time
    from urllib.error import URLError

    if not 1 <= attempts <= 5:
        raise ValueError("attempts must be between 1 and 5")
    if delay_seconds < 0:
        raise ValueError("delay_seconds must be non-negative")
    sleeper = sleep or time.sleep
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except (URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_error = exc
            if attempt < attempts:
                sleeper(delay_seconds * attempt)
    raise last_error
