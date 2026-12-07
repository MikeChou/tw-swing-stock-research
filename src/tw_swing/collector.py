"""Fetch latest official TWSE/TPEx quote snapshots and normalize them."""
from __future__ import annotations
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any
from .sources import roc_date_to_iso

TWSE_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
TPEX_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TWSwingResearch/0.1; +https://github.com/MikeChou/tw-swing-stock-research)", "Accept": "application/json"}


def fetch_json(url: str, timeout: int = 30) -> Any:
    request = urllib.request.Request(url, headers=HEADERS)
    transient_http = {408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524, 525, 526}
    payload = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}: {url}")
                payload = response.read()
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in transient_http or attempt == 2:
                raise
            time.sleep(0.5 * (2 ** attempt))
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
            time.sleep(0.5 * (2 ** attempt))
    try:
        return json.loads(payload.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Invalid JSON from {url}") from exc


def _pick(row: dict, *keys: str):
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return None


def _num(value):
    if value is None:
        return None
    text = str(value).strip().replace(",", "").replace("%", "")
    if text in ("", "-", "--", "N/A"):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _normalize(row: dict, market: str) -> dict:
    if market == "TWSE":
        code = _pick(row, "Code", "證券代號")
        name = _pick(row, "Name", "證券名稱")
        date = _pick(row, "Date", "資料日期")
        open_ = _pick(row, "OpeningPrice", "開盤價")
        high = _pick(row, "HighestPrice", "最高價")
        low = _pick(row, "LowestPrice", "最低價")
        close = _pick(row, "ClosingPrice", "收盤價")
        volume = _pick(row, "TradeVolume", "成交股數")
        value = _pick(row, "TradeValue", "成交金額")
        change = _pick(row, "Change", "漲跌價差")
    else:
        code = _pick(row, "SecuritiesCompanyCode", "Code", "證券代號")
        name = _pick(row, "CompanyName", "Name", "證券名稱")
        date = _pick(row, "Date", "資料日期")
        open_ = _pick(row, "Open", "OpeningPrice", "開盤")
        high = _pick(row, "High", "HighestPrice", "最高")
        low = _pick(row, "Low", "LowestPrice", "最低")
        close = _pick(row, "Close", "ClosingPrice", "收盤")
        volume = _pick(row, "TradingShares", "TradeVolume", "成交股數")
        value = _pick(row, "TransactionAmount", "TradeValue", "成交金額")
        change = _pick(row, "Change", "漲跌")
    if not code or not date:
        raise ValueError(f"{market}: missing security code or date")
    date_text = str(date).strip()
    trade_date = roc_date_to_iso(date_text) if len(date_text) == 7 and date_text.isdigit() else date_text
    return {
        "market": market, "symbol": str(code).strip(), "name": str(name or "").strip(),
        "trade_date": trade_date, "open": _num(open_), "high": _num(high),
        "low": _num(low), "close": _num(close), "volume": _num(volume),
        "turnover": _num(value), "change": _num(change),
    }


def collect_latest() -> dict:
    collected_at = datetime.now(timezone.utc).isoformat()
    results = {}
    errors = {}
    for market, url in (("TWSE", TWSE_URL), ("TPEX", TPEX_URL)):
        try:
            raw = fetch_json(url)
            if not isinstance(raw, list):
                raise ValueError(f"{market}: expected JSON array")
            normalized = [_normalize(row, market) for row in raw if isinstance(row, dict)]
            if not normalized:
                raise ValueError(f"{market}: empty data array")
            dates = sorted({row["trade_date"] for row in normalized})
            results[market] = {"trade_date": dates[-1], "raw_count": len(raw), "rows": normalized}
        except Exception as exc:
            errors[market] = f"{type(exc).__name__}: {exc}"
    return {"collected_at": collected_at, "markets": results, "errors": errors}
