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



TPEX_TRADING_STOCK = "https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock"


def _tpex_date(value: Any) -> str:
    text = str(value or "").strip().replace("/", "").replace(" ", "")
    if len(text) == 7 and text.isdigit():
        return roc_date_to_iso(text)
    if len(text) == 8 and text.isdigit():
        return f"{text[:4]}-{text[4:6]}-{text[6:]}"
    raise ValueError(f"invalid TPEx ROC date: {value!r}")


def parse_tpex_trading_stock(payload: dict, symbol: str, requested_month: str) -> list[dict]:
    """Parse TPEx afterTrading/tradingStock monthly response.

    TPEx reports volume and turnover in thousand shares and thousand TWD.
    Normalize both to shares and TWD to match the TWSE storage contract.
    """
    if not isinstance(payload, dict):
        raise ValueError("TPEx tradingStock response must be an object")
    tables = payload.get("tables")
    if isinstance(tables, list) and tables:
        table = next((item for item in tables if isinstance(item, dict) and item.get("data")), tables[0])
        fields, data = table.get("fields") or [], table.get("data") or []
    else:
        fields, data = payload.get("fields") or [], payload.get("data") or []
    if not fields or not isinstance(data, list):
        raise ValueError("TPEx tradingStock response missing fields/data")
    indexes = {str(name).strip(): i for i, name in enumerate(fields)}
    aliases = {
        "date": ("日期", "日 期", "交易日期"),
        "volume": ("成交仟股", "成交千股"),
        "turnover": ("成交仟元", "成交千元"),
        "open": ("開盤", "開盤價"),
        "high": ("最高", "最高價"),
        "low": ("最低", "最低價"),
        "close": ("收盤", "收盤價"),
        "change": ("漲跌", "漲跌價差"),
        "count": ("筆數", "成交筆數"),
    }
    resolved = {}
    for key, choices in aliases.items():
        match = next((name for name in choices if name in indexes), None)
        if match is None:
            raise ValueError(f"TPEx tradingStock missing column: {key}; received fields={list(indexes)}")
        resolved[key] = indexes[match]
    rows = []
    for raw in data:
        if not isinstance(raw, (list, tuple)) or len(raw) < len(fields):
            continue
        trade_date = _tpex_date(raw[resolved["date"]])
        if trade_date[:7] != requested_month:
            continue
        volume_thousands = _number(raw[resolved["volume"]])
        turnover_thousands = _number(raw[resolved["turnover"]])
        rows.append({
            "market": "TPEx",
            "symbol": str(symbol).strip(),
            "trade_date": trade_date,
            "open": _number(raw[resolved["open"]]),
            "high": _number(raw[resolved["high"]]),
            "low": _number(raw[resolved["low"]]),
            "close": _number(raw[resolved["close"]]),
            "volume_shares": volume_thousands * 1000 if volume_thousands is not None else None,
            "turnover_twd": turnover_thousands * 1000 if turnover_thousands is not None else None,
            "change": _number(raw[resolved["change"]]),
            "trade_count": _number(raw[resolved["count"]]),
            "source_note": "",
            "source_endpoint": TPEX_TRADING_STOCK,
            "price_adjustment": "unadjusted",
            "source_period": requested_month,
            "source_volume_unit": "thousand_shares",
            "source_turnover_unit": "thousand_twd",
        })
    return rows


def fetch_tpex_monthly_history(symbol: str, year_month: str) -> list[dict]:
    """Fetch one TPEx-listed security's official daily rows for YYYY-MM."""
    if len(year_month) != 7 or year_month[4] != "-":
        raise ValueError("year_month must be YYYY-MM")
    year, month = int(year_month[:4]), int(year_month[5:])
    if month < 1 or month > 12:
        raise ValueError("invalid month")
    query_date = f"{year}/{month:02d}/01"
    url = TPEX_TRADING_STOCK + "?" + urlencode({
        "code": str(symbol).strip(), "date": query_date, "response": "json"
    })
    return parse_tpex_trading_stock(fetch_json(url), symbol, year_month)
