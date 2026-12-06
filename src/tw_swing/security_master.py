"""Official TWSE/TPEx issuer master adapters.

Each exchange is fetched and parsed independently. These are current snapshots,
not point-in-time history; effective dates are never fabricated.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .collector import fetch_json
from .industry_codes import INDUSTRY_DICTIONARY_VERSION, industry_name

TWSE_MASTER_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
TPEX_MASTER_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"



def classify_instrument_type(market: str, symbol: str) -> tuple[str, str]:
    """Classify instrument types only where exchange code rules are explicit.

    Anything outside the verified patterns remains unclassified.
    """
    code = str(symbol).strip().upper()
    if market == "TWSE":
        if (len(code) == 6 and code.startswith("91") and code.isdigit()) or (
            len(code) == 4 and code.isdigit() and 9101 <= int(code) <= 9299
        ):
            return "TDR", "classified_by_twse_official_security_code_rule"
        if len(code) == 5 and code[:4].isdigit() and code[4] in "AW":
            return "preferred_share", "classified_by_twse_official_security_code_rule"
        if len(code) == 6 and code.isdigit() and code[:2] in {
            "03", "04", "05", "06", "07", "08"
        }:
            return "warrant", "classified_by_twse_official_security_code_rule"
        if len(code) in (4, 6) and code.isdigit() and code.startswith("00"):
            if code[2] in "56789":
                return "ETF", "classified_by_twse_official_security_code_rule"
            return "fund_beneficiary_certificate", "classified_by_twse_official_security_code_rule"
        if len(code) == 4 and code.isdigit() and code[0] in "123456789":
            return "ordinary_share", "classified_by_twse_official_security_code_rule"
    elif market == "TPEx":
        if (len(code) == 6 and code.startswith("91") and code.isdigit()) or (
            len(code) == 4 and code.isdigit() and 9101 <= int(code) <= 9299
        ):
            return "TDR", "classified_by_tpex_official_security_code_rule"
        if len(code) == 5 and code[:4].isdigit() and code[4] in "ABCDEFGHIJKLMNOPQRSTUVWXY":
            return "preferred_share", "classified_by_tpex_official_security_code_rule"
        if len(code) == 6 and code[:2] in {"70", "71", "72", "73"}:
            return "warrant", "classified_by_tpex_official_security_code_rule"
        if len(code) == 4 and code.isdigit() and code[0] in "123456789":
            return "ordinary_share", "classified_by_tpex_official_security_code_rule"
    else:
        raise ValueError(f"unsupported market: {market}")
    return "unclassified", "not_verified_by_official_instrument_catalog"


def _value(row: dict, *keys: str) -> str | None:
    for key in keys:
        value = row.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _parse_rows(payload: Any, market: str, endpoint: str, fetched_at: str) -> list[dict]:
    if not isinstance(payload, list) or not payload:
        raise ValueError(f"{market} security master must be a non-empty JSON array")
    parsed: list[dict] = []
    seen: set[str] = set()
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise ValueError(f"{market} row {index} must be an object")
        # TWSE uses Chinese field names; TPEx uses English field names.
        symbol = _value(row, "公司代號", "SecuritiesCompanyCode")
        company_name = _value(row, "公司名稱", "CompanyName")
        short_name = _value(row, "公司簡稱", "CompanyAbbreviation")
        industry_code_raw = _value(row, "產業別", "SecuritiesIndustryCode")
        instrument_type, instrument_type_status = classify_instrument_type(market, symbol)
        # TWSE uses industry code 91 for TDR records in this issuer master;
        # it is a security-type marker, not an industry classification.
        if instrument_type == "TDR" and market == "TWSE" and industry_code_raw == "91":
            industry_code = None
        else:
            industry_code = industry_code_raw.zfill(2) if industry_code_raw and industry_code_raw.isdigit() else industry_code_raw
        report_date = _value(row, "出表日期", "Date")
        listing_date = _value(row, "上市日期", "上櫃日期", "DateOfListing")
        business_no = _value(row, "營利事業統一編號", "UnifiedBusinessNo.")
        if not symbol or not symbol.isdigit():
            raise ValueError(f"{market} row {index} has missing/invalid company code")
        if not company_name:
            raise ValueError(f"{market} row {index} has missing company name")
        if symbol in seen:
            raise ValueError(f"{market} duplicate company code: {symbol}")
        if industry_code and not industry_code.isdigit():
            raise ValueError(f"{market} row {index} has invalid industry code")
        seen.add(symbol)
        parsed.append({
            "market": market,
            "symbol": symbol,
            "name": short_name or company_name,
            "company_name": company_name,
            "industry_code": industry_code,
            "source_industry_code": industry_code_raw,
            "industry_name": industry_name(market, industry_code),
            "industry_dictionary_version": INDUSTRY_DICTIONARY_VERSION,
            "instrument_type": instrument_type,
            "instrument_type_status": instrument_type_status,
            "listing_status": "present_in_current_official_master",
            "listing_date": listing_date,
            "source_report_date": report_date,
            "unified_business_no": business_no,
            "effective_from": None,
            "effective_to": None,
            "source_endpoint": endpoint,
            "fetched_at": fetched_at,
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
            industry_applicable = [row for row in rows if row["instrument_type"] != "TDR"]
            results[market] = {
                "row_count": len(rows),
                "rows": rows,
                "industry_applicable_count": len(industry_applicable),
                "industry_code_coverage": sum(bool(row["industry_code"]) for row in industry_applicable),
                "industry_code_coverage_ratio": round(
                    sum(bool(row["industry_code"]) for row in industry_applicable)
                    / len(industry_applicable), 4
                ) if industry_applicable else 0.0,
                "industry_name_mapped_count": sum(bool(row["industry_name"]) for row in industry_applicable),
                "industry_name_mapping_ratio": round(
                    sum(bool(row["industry_name"]) for row in industry_applicable)
                    / len(industry_applicable), 4
                ) if industry_applicable else 0.0,
                "unknown_industry_codes": sorted({
                    row["industry_code"] for row in rows
                    if row["industry_code"] and not row["industry_name"]
                }),
                "industry_classification_complete": all(
                    row["instrument_type"] == "TDR"
                    or (row["industry_code"] and row["industry_name"])
                    for row in rows
                ),
                "industry_name_dictionary_available": any(row["industry_name"] for row in rows),
                "instrument_type_classification_complete": all(\n                    row["instrument_type"] != "unclassified" for row in rows\n                ),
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
        "instrument_type_classification_complete": all(\n            block["instrument_type_classification_complete"] for block in results.values()\n        ) and len(results) == 2,
    }
