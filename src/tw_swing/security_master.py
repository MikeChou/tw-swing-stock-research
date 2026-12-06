"""Official TWSE/TPEx issuer master adapters.

The two markets are fetched and parsed independently. The source datasets are
current snapshots, not point-in-time history; effective dates are therefore
left unknown rather than fabricated.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .collector import fetch_json

TWSE_MASTER_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
TPEX_MASTER_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"


def _value(row: dict, *keys: str) -> str | None:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _parse_rows(payload: Any, market: str, endpoint: str, fetched_at: str) -> list[dict]:
    if not isinstance(payload, list) or not payload:
        raise ValueError(f"{market} security master must be a non-empty JSON array")
    parsed = []
    seen: set[str] = set()
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise ValueError(f"{market} row {index} must be an object")
        symbol = _value(row, "公司代號", "公司代碼", "Code")
        name = _value(row, "公司名稱", "公司簡稱", "CompanyName", "Name")
        industry = _value(row, "產業別", "產業類別", "Industry")
        report_date = _value(row, "出表日期", "資料日期", "Date")
        listing_date = _value(row, "上市日期", "上櫃日期", "掛牌日期", "ListingDate")
        if not symbol or not symbol.isdigit():
            raise ValueError(f"{market} row {index} has missing/invalid company code")
        if not name:
            raise ValueError(f"{market} row {index} has missing company name")
        if symbol in seen:
            raise ValueError(f"{market} duplicate company code: {symbol}")
        seen.add(symbol)
        parsed.append({
            "market": market,
            "symbol": symbol,
            "name": name,
            "industry_code": None,
            "industry_name": industry,
            "instrument_type": "unclassified",
            "listing_status": "present_in_current_official_master",
            "listing_date": listing_date,
            "source_report_date": report_date,
            "effective_from": None,
            "effective_to": None,
            "source_endpoint": endpoint,
            "fetched_at": fetched_at,
            "raw_industry_value": industry,
        })
    return sorted(parsed, key=lambda item: item["symbol"])


def parse_twse_security_master(payload: Any, fetched_at: str | None = None) -> list[dict]:
    stamp = fetched_at or datetime.now(timezone.utc).isoformat()
    return _parse_rows(payload, "TWSE", TWSE_MASTER_URL, stamp)


def parse_tpex_security_master(payload: Any, fetched_at: str | None = None) -> list[dict]:
    stamp = fetched_at or datetime.now(timezone.utc).isoformat()
    return _parse_rows(payload, "TPEx", TPEX_MASTER_URL, stamp)


def fetch_twse_security_master() -> list[dict]:
    return parse_twse_security_master(fetch_json(TWSE_MASTER_URL))


def fetch_tpex_security_master() -> list[dict]:
    return parse_tpex_security_master(fetch_json(TPEX_MASTER_URL))


def collect_security_masters() -> dict:
    """Collect both exchanges independently; one source failure won't erase the other."""
    results, errors = {}, {}
    for market, fetcher in (("TWSE", fetch_twse_security_master), ("TPEx", fetch_tpex_security_master)):
        try:
            rows = fetcher()
            results[market] = {
                "row_count": len(rows),
                "rows": rows,
                "industry_classification_complete": all(row["industry_name"] for row in rows),
                "effective_history_available": False,
            }
        except Exception as exc:
            errors[market] = f"{type(exc).__name__}: {exc}"
    return {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "markets": results,
        "errors": errors,
        "complete_security_master": len(results) == 2,
        "point_in_time_industry_history": False,
    }
