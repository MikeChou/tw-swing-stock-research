"""Collect latest official institutional-flow and monthly-revenue snapshots.

This module deliberately reports coverage; it never substitutes missing values with zero.
"""
from __future__ import annotations
from datetime import datetime
from typing import Any
from urllib.parse import urlencode
from .collector import fetch_json

TWSE_FLOW_BASE = "https://www.twse.com.tw/rwd/zh/fund/T86"
TPEX_FLOW = "https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading"
TWSE_REVENUE = "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"
TPEX_REVENUE = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"


def _num(value: Any) -> float | None:
    if value is None:
        return None
    s = str(value).strip().replace(",", "").replace("%", "")
    if not s or s in {"-", "--", "N/A", "null"}:
        return None
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _first(row: dict, aliases: tuple[str, ...]) -> Any:
    for key in aliases:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return None


def _rows(payload: Any) -> list[dict]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("data", "aaData", "tables", "result"):
            value = payload.get(key)
            if isinstance(value, list):
                if value and isinstance(value[0], dict):
                    return value
                if value and isinstance(value[0], list):
                    headers = payload.get("fields") or payload.get("title") or []
                    return [dict(zip(headers, row)) for row in value] if headers else []
        # TWSE T86 response: data rows are arrays and fields live in fields.
        fields = payload.get("fields") or payload.get("title") or []
        data = payload.get("data")
        if isinstance(fields, list) and isinstance(data, list) and data and isinstance(data[0], list):
            return [dict(zip(fields, row)) for row in data]
    return []


def _pick_number(row: dict, aliases: tuple[str, ...]) -> float | None:
    return _num(_first(row, aliases))


def _normalize_flow(row: dict, market: str) -> dict | None:
    symbol = _first(row, ("證券代號", "股票代號", "代號", "SecuritiesCompanyCode", "Code", "代碼"))
    if symbol is None:
        return None
    # Official field names vary between TWSE and TPEx. Keep each institution separate.
    foreign = _pick_number(row, ("外陸資買賣超股數(不含外資自營商)", "外資及陸資買賣超股數", "外資買賣超", "ForeignNet", "外陸資買賣超"))
    trust = _pick_number(row, ("投信買賣超股數", "投信買賣超", "InvestmentTrustNet"))
    dealer = _pick_number(row, ("自營商買賣超股數", "自營商買賣超", "DealerNet"))
    if foreign is None and trust is None and dealer is None:
        # Preserve raw row for schema inspection, but do not mark it usable.
        return {"market": market, "symbol": str(symbol).strip(), "usable": False, "raw": row}
    return {"market": market, "symbol": str(symbol).strip(), "foreign_net": foreign,
            "trust_net": trust, "dealer_net": dealer,
            "usable": all(v is not None for v in (foreign, trust, dealer))}


def _normalize_revenue(row: dict, market: str) -> dict | None:
    symbol = _first(row, ("公司代號", "證券代號", "Code", "SecuritiesCompanyCode"))
    if symbol is None:
        return None
    yoy = _pick_number(row, ("營業收入-去年同月增減(%)", "去年同月增減(%)", "營業收入年增率", "YoY"))
    period = _first(row, ("資料年月", "年月", "資料日期", "Date"))
    return {"market": market, "symbol": str(symbol).strip(), "period": str(period or ""),
            "revenue_yoy_pct": yoy, "usable": yoy is not None, "raw": row}


def collect_flow_and_revenue(trade_date: str) -> dict:
    roc = f"{int(trade_date[:4])-1911}{trade_date[5:7]}{trade_date[8:10]}"
    flow_payloads: dict[str, Any] = {}
    errors: dict[str, str] = {}
    urls = {
        "TWSE": TWSE_FLOW_BASE + "?" + urlencode({"date": trade_date.replace("-", ""),
                    "selectType": "ALLBUT0999", "response": "json"}),
        "TPEX": TPEX_FLOW,
    }
    revenue_urls = {"TWSE": TWSE_REVENUE, "TPEX": TPEX_REVENUE}
    flows, revenues = {}, {}
    for market, url in urls.items():
        try:
            payload = fetch_json(url)
            rows = _rows(payload)
            if not rows:
                raise ValueError("empty_or_unrecognized_flow_schema")
            flows[market] = [_normalize_flow(r, market) for r in rows]
            flows[market] = [r for r in flows[market] if r]
            flow_payloads[market] = {"row_count": len(rows), "sample_fields": list(rows[0].keys())}
        except Exception as exc:
            errors[f"{market}_flow"] = f"{type(exc).__name__}: {exc}"
    for market, url in revenue_urls.items():
        try:
            rows = _rows(fetch_json(url))
            if not rows:
                raise ValueError("empty_or_unrecognized_revenue_schema")
            normalized = [_normalize_revenue(r, market) for r in rows]
            revenues[market] = [r for r in normalized if r]
            flow_payloads[f"{market}_revenue"] = {"row_count": len(rows), "sample_fields": list(rows[0].keys())}
        except Exception as exc:
            errors[f"{market}_revenue"] = f"{type(exc).__name__}: {exc}"
    return {"collected_at": datetime.utcnow().isoformat() + "Z", "trade_date": trade_date,
            "roc_trade_date": roc, "flows": flows, "revenues": revenues,
            "schemas": flow_payloads, "errors": errors}
