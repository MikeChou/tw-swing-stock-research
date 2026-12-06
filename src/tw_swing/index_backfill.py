"""Bounded, resumable daily benchmark-index backfill."""
from __future__ import annotations
import json
import time
from datetime import date, timedelta
from pathlib import Path
from .index_history import fetch_twse_index_day, fetch_tpex_index_day
from .index_store import IndexHistoryStore

FETCHERS = {"TWSE": fetch_twse_index_day, "TPEx": fetch_tpex_index_day}


def iter_weekdays(start_date, end_date):
    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("dates must be ISO YYYY-MM-DD") from exc
    if start.isoformat() != start_date or end.isoformat() != end_date:
        raise ValueError("dates must be canonical ISO YYYY-MM-DD")
    if start > end:
        raise ValueError("start_date must not be after end_date")
    days, current = [], start
    while current <= end:
        if current.weekday() < 5:
            days.append(current.isoformat())
        current += timedelta(days=1)
    return days


def validate_trading_dates_by_market(trading_dates_by_market, fetchers=None):
    fetchers = fetchers or FETCHERS
    if not isinstance(trading_dates_by_market, dict) or not trading_dates_by_market:
        raise ValueError("trading_dates_by_market must be a non-empty market-to-dates mapping")
    result = {}
    for market, dates in trading_dates_by_market.items():
        if market not in fetchers:
            raise ValueError(f"unsupported benchmark market: {market}")
        if not isinstance(dates, list) or not dates:
            raise ValueError(f"{market} trading dates must be a non-empty list")
        normalized, seen = [], set()
        for value in dates:
            try:
                parsed = date.fromisoformat(value)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{market} trading date must be ISO YYYY-MM-DD: {value!r}") from exc
            if parsed.isoformat() != value:
                raise ValueError(f"{market} trading date must be canonical ISO YYYY-MM-DD: {value!r}")
            if parsed.weekday() >= 5:
                raise ValueError(f"{market} trading date cannot be a weekend: {value}")
            if value in seen:
                raise ValueError(f"{market} trading dates contain duplicates: {value}")
            seen.add(value)
            normalized.append(value)
        result[market] = sorted(normalized)
    return result


def read_checkpoint(path):
    p = Path(path)
    if not p.exists():
        return {"completed": {}, "failures": {}}
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("completed"), dict):
        raise ValueError("invalid index checkpoint")
    data.setdefault("failures", {})
    return data


def write_checkpoint(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def _backfill_dates(dates_by_market, db_path, checkpoint_path, retries,
                    delay_seconds, sleep, fetchers):
    if not 1 <= retries <= 5:
        raise ValueError("retries must be between 1 and 5")
    if delay_seconds < 0:
        raise ValueError("delay_seconds must be non-negative")
    dates_by_market = validate_trading_dates_by_market(dates_by_market, fetchers)
    checkpoint = read_checkpoint(checkpoint_path)
    store = IndexHistoryStore(db_path)
    counts = {"completed": 0, "skipped": 0, "failed": 0, "inserted": 0, "duplicates": 0}
    errors = []
    for market, days in dates_by_market.items():
        fetcher = fetchers[market]
        for day in days:
            key = market + "|" + day
            if key in checkpoint["completed"]:
                counts["skipped"] += 1
                continue
            last_error = None
            for attempt in range(1, retries + 1):
                try:
                    rows = fetcher(day)
                    if not isinstance(rows, list) or not rows:
                        raise ValueError("official endpoint returned no index rows")
                    if any(row.get("market") != market or row.get("trade_date") != day for row in rows):
                        raise ValueError("market/date mismatch in fetched index rows")
                    result = store.insert_rows(rows)
                    checkpoint["completed"][key] = {
                        "row_count": result["processed"],
                        "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    }
                    checkpoint["failures"].pop(key, None)
                    counts["completed"] += 1
                    counts["inserted"] += result["inserted"]
                    counts["duplicates"] += result["duplicates"]
                    last_error = None
                    break
                except Exception as exc:
                    last_error = type(exc).__name__ + ": " + str(exc)
                    if attempt < retries:
                        sleep(min(2 ** (attempt - 1), 8))
            if last_error:
                checkpoint["failures"][key] = {"error": last_error, "attempts": retries}
                counts["failed"] += 1
                errors.append({"market": market, "trade_date": day, "error": last_error})
            write_checkpoint(checkpoint_path, checkpoint)
            sleep(delay_seconds)
    all_days = sorted({day for days in dates_by_market.values() for day in days})
    return {"date_count": len(all_days), "dates_by_market": dates_by_market,
            "counts": counts, "errors": errors, "coverage": store.coverage(),
            "checkpoint": checkpoint}


def backfill_indices(start_date, end_date, db_path, checkpoint_path, retries=3,
                     delay_seconds=1.0, sleep=time.sleep, fetchers=None):
    fetchers = fetchers or FETCHERS
    days = iter_weekdays(start_date, end_date)
    return _backfill_dates({market: days for market in fetchers}, db_path,
                           checkpoint_path, retries, delay_seconds, sleep, fetchers)


def backfill_indices_for_dates(trading_dates_by_market, db_path, checkpoint_path,
                               retries=3, delay_seconds=1.0, sleep=time.sleep,
                               fetchers=None):
    """Backfill only dates supplied by verified exchange-session observations.

    Unlike the broad weekday helper, this path never requests weekends or
    market holidays merely because they are weekdays.
    """
    fetchers = fetchers or FETCHERS
    return _backfill_dates(trading_dates_by_market, db_path, checkpoint_path,
                           retries, delay_seconds, sleep, fetchers)
