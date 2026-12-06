"""Historical daily price adapters.

Historical prices are stored as source-reported, unadjusted observations.
Corporate-action adjustment is a separate downstream step and must not be
silently inferred by this collector.
"""
from __future__ import annotations

from datetime import date
from typing import Any
from urllib.parse import urlencode

from .collector import fetch_json
from .sources import roc_date_to_iso

TWSE_STOCK_DAY = "https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY"


def _number(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "--", "---", "X"}:
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _roc_date(value: Any) -> str:
    text = str(value or "").strip()
    # STOCK_DAY normally returns ROC dates with slashes (115/12/01);
    # some feeds may return compact 7-digit ROC dates (1151201).
    compact = text.replace("/", "").replace(" ", "")
    if len(compact) != 7 or not compact.isdigit():
        raise ValueError(f"invalid TWSE ROC date: {text!r}")
    return roc_date_to_iso(compact)


def parse_twse_stock_day(payload: dict, symbol: str, requested_month: str) -> list[dict]:
    """Parse one TWSE STOCK_DAY monthly response (YYYY-MM)."""
    if not isinstance(payload, dict):
        raise ValueError("TWSE STOCK_DAY response must be an object")
    if payload.get("stat") != "OK":
        # Distinguish no-trading month / invalid symbol from a successful empty set.
        raise ValueError(f"TWSE STOCK_DAY status: {payload.get('stat', 'missing stat')}")
    fields = payload.get("fields") or []
    data = payload.get("data") or []
    if not fields or not isinstance(data, list):
        raise ValueError("TWSE STOCK_DAY response missing fields/data")
    indexes = {str(name).strip(): i for i, name in enumerate(fields)}
    required = ("日期", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數", "註記")
    missing = [name for name in required if name not in indexes]
    if missing:
        raise ValueError("TWSE STOCK_DAY missing columns: " + ", ".join(missing))

    rows = []
    for raw in data:
        if not isinstance(raw, (list, tuple)) or len(raw) < len(fields):
            continue
        trade_date = _roc_date(raw[indexes["日期"]])
        if trade_date[:7] != requested_month:
            continue
        rows.append({
            "market": "TWSE",
            "symbol": str(symbol).strip(),
            "trade_date": trade_date,
            "open": _number(raw[indexes["開盤價"]]),
            "high": _number(raw[indexes["最高價"]]),
            "low": _number(raw[indexes["最低價"]]),
            "close": _number(raw[indexes["收盤價"]]),
            "volume_shares": _number(raw[indexes["成交股數"]]),
            "turnover_twd": _number(raw[indexes["成交金額"]]),
            "change": _number(raw[indexes["漲跌價差"]]),
            "trade_count": _number(raw[indexes["成交筆數"]]),
            "source_note": str(raw[indexes["註記"]] or "").strip(),
            "source_endpoint": TWSE_STOCK_DAY,
            "price_adjustment": "unadjusted",
            "source_period": requested_month,
        })
    return rows


def fetch_twse_monthly_history(symbol: str, year_month: str) -> list[dict]:
    """Fetch one listed security's official daily rows for YYYY-MM."""
    if len(year_month) != 7 or year_month[4] != "-":
        raise ValueError("year_month must be YYYY-MM")
    year, month = int(year_month[:4]), int(year_month[5:])
    if month < 1 or month > 12:
        raise ValueError("invalid month")
    # Use the first calendar day; the official endpoint returns the whole month.
    query_date = f"{year}{month:02d}01"
    url = TWSE_STOCK_DAY + "?" + urlencode({
        "response": "json", "date": query_date, "stockNo": str(symbol).strip()
    })
    return parse_twse_stock_day(fetch_json(url), symbol, year_month)
