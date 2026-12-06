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

# TPEx OpenAPI uses long English labels (including a deliberate space in one
# label); TWSE T86 uses Chinese labels. Keep source-specific aliases explicit.
TPEX_FOREIGN_NET = (
    "Foreign Investors include Mainland Area Investors "
    "(Foreign Dealers excluded)-Difference"
)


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
    # TPEx has some keys with leading/trailing whitespace. Strip key edges,
    # but do not rewrite interior text: source labels are schema identifiers.
    normalized = {str(key).strip(): value for key, value in row.items()}
    for key in aliases:
        if key in normalized and normalized[key] not in (None, ""):
            return normalized[key]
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

    if market == "TPEX":
        foreign_aliases = (
            TPEX_FOREIGN_NET,
            "ForeignInvestorsInclude MainlandAreaInvestors-Difference",
            "ForeignNet",
        )
        trust_aliases = ("SecuritiesInvestmentTrustCompanies-Difference", "InvestmentTrustNet")
        dealer_aliases = ("Dealers-Difference", "DealerNet")
        total_aliases = ("TotalDifference",)
    else:
        foreign_aliases = (
            "外陸資買賣超股數(不含外資自營商)",
            "外資及陸資買賣超股數",
            "外資買賣超",
            "ForeignNet",
            "外陸資買賣超",
        )
        trust_aliases = ("投信買賣超股數", "投信買賣超", "InvestmentTrustNet")
        dealer_aliases = ("自營商買賣超股數", "自營商買賣超", "DealerNet")
        total_aliases = ("三大法人買賣超股數",)

    foreign = _pick_number(row, foreign_aliases)
    trust = _pick_number(row, trust_aliases)
    dealer = _pick_number(row, dealer_aliases)
    total = _pick_number(row, total_aliases)
    components = (foreign, trust, dealer)
    components_present = all(value is not None for value in components)
    total_present = total is not None
    reconciliation_difference = (
        foreign + trust + dealer - total
        if components_present and total_present else None
    )
    reconciled = (
        reconciliation_difference is not None
        and abs(reconciliation_difference) <= 1
    )
    quality_issue = None
    if not components_present:
        quality_issue = "missing_institution_component"
    elif not total_present:
        quality_issue = "missing_official_total"
    elif not reconciled:
        quality_issue = "institution_total_mismatch"

    return {
        "market": market, "symbol": str(symbol).strip(),
        "foreign_net": foreign, "trust_net": trust, "dealer_net": dealer,
        "total_net": total,
        "reconciliation_difference": reconciliation_difference,
        "reconciled": reconciled,
        "usable": quality_issue is None,
        "quality_issue": quality_issue,
    }


def _normalize_revenue(row: dict, market: str) -> dict | None:
    symbol = _first(row, ("公司代號", "證券代號", "Code", "SecuritiesCompanyCode"))
    if symbol is None:
        return None
    yoy = _pick_number(row, ("營業收入-去年同月增減(%)", "去年同月增減(%)", "營業收入年增率", "YoY"))
    period = _first(row, ("資料年月", "年月"))
    report_date = _first(row, ("出表日期", "資料日期", "Date"))
    # Official current-revenue feeds expose the latest reported month, not a
    # complete point-in-time history. Preserve both month and table date;
    # never interpret the table date as the original filing/publication time.
    period_text = str(period or "").strip()
    period_iso = None
    if len(period_text) == 5 and period_text.isdigit():
        roc_year, month = int(period_text[:3]), int(period_text[3:])
        if 1 <= month <= 12 and roc_year > 0:
            period_iso = f"{roc_year + 1911:04d}-{month:02d}"
    return {
        "market": market, "symbol": str(symbol).strip(),
        "period": period_text, "period_iso": period_iso,
        "table_date": str(report_date or "").strip(),
        "revenue_yoy_pct": yoy, "usable": yoy is not None and period_iso is not None,
        "history_limitation": "latest_period_only_no_point_in_time_history",
        "raw": row,
    }


def collect_flow_and_revenue(trade_date: str) -> dict:
    roc = f"{int(trade_date[:4])-1911}{trade_date[5:7]}{trade_date[8:10]}"
    schemas: dict[str, Any] = {}
    errors: dict[str, str] = {}
    urls = {
        "TWSE": TWSE_FLOW_BASE + "?" + urlencode({
            "date": trade_date.replace("-", ""), "selectType": "ALLBUT0999", "response": "json"
        }),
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
            flows[market] = [item for item in (_normalize_flow(r, market) for r in rows) if item]
            schemas[market] = {"row_count": len(rows), "sample_fields": list(rows[0].keys())}
        except Exception as exc:
            errors[f"{market}_flow"] = f"{type(exc).__name__}: {exc}"
    for market, url in revenue_urls.items():
        try:
            rows = _rows(fetch_json(url))
            if not rows:
                raise ValueError("empty_or_unrecognized_revenue_schema")
            normalized = [_normalize_revenue(r, market) for r in rows]
            revenues[market] = [item for item in normalized if item]
            schemas[f"{market}_revenue"] = {"row_count": len(rows), "sample_fields": list(rows[0].keys())}
        except Exception as exc:
            errors[f"{market}_revenue"] = f"{type(exc).__name__}: {exc}"
    return {
        "collected_at": datetime.utcnow().isoformat() + "Z",
        "trade_date": trade_date, "roc_trade_date": roc,
        "flows": flows, "revenues": revenues, "schemas": schemas, "errors": errors,
    }
