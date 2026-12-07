"""Normalize official TWSE/TPEx ex-right and ex-dividend event sources."""
from __future__ import annotations

from typing import Any

from .sources import roc_date_to_iso


def _number(value: Any, field: str, *, required: bool = False) -> float | None:
    if value is None or str(value).strip() in ("", "-", "--", "N/A"):
        if required:
            raise ValueError(f"missing required corporate-action field: {field}")
        return None
    try:
        number = float(str(value).replace(",", "").strip())
    except ValueError as exc:
        raise ValueError(f"invalid numeric corporate-action field: {field}") from exc
    if number < 0 or number != number or number in (float("inf"), float("-inf")):
        raise ValueError(f"invalid numeric corporate-action field: {field}")
    return number


def _roc_chinese_date(value: Any) -> str:
    text = str(value or "").strip()
    if "年" in text and "月" in text and "日" in text:
        year = text.split("年", 1)[0]
        # Parse exact Chinese ROC date, rejecting malformed text.
        month_text, day_text = text.split("年", 1)[1].split("月", 1)
        day_text = day_text.split("日", 1)[0]
        return roc_date_to_iso(f"{int(year):03d}{int(month_text):02d}{int(day_text):02d}")
    compact = text.replace("/", "").replace("-", "").replace(" ", "")
    return roc_date_to_iso(compact)


def parse_twse_exright_results(payload: Any) -> list[dict]:
    """Parse TWSE TWT49U result rows; official reference price is authoritative."""
    if not isinstance(payload, dict) or payload.get("stat") != "OK":
        raise ValueError("TWSE TWT49U response status is not OK")
    fields, data = payload.get("fields"), payload.get("data")
    if not isinstance(fields, list) or not isinstance(data, list):
        raise ValueError("TWSE TWT49U response is missing fields/data arrays")
    required = ["資料日期", "股票代號", "除權息前收盤價", "除權息參考價", "權/息"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TWSE TWT49U missing columns: {missing}")
    index = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, list) or len(row) < len(fields):
            raise ValueError(f"TWSE TWT49U malformed row {row_number}")
        symbol = str(row[index["股票代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[index["除權息前收盤價"]], "previous_close", required=True)
        reference = _number(row[index["除權息參考價"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TWSE TWT49U invalid prices in row {row_number}")
        parsed.append({
            "market": "TWSE", "symbol": symbol,
            "effective_date": _roc_chinese_date(row[index["資料日期"]]),
            "event_type": "ex_right_dividend",
            "event_kind": str(row[index["權/息"]]).strip(),
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.twse.com.tw/rwd/zh/exRight/TWT49U",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed


def parse_tpex_exright_prepost(payload: Any) -> list[dict]:
    """Parse TPEx upcoming events; previous close/reference price are not in this feed."""
    if not isinstance(payload, list) or not payload:
        raise ValueError("TPEx ex-right prepost must be a non-empty JSON array")
    parsed = []
    for row_number, row in enumerate(payload):
        if not isinstance(row, dict):
            raise ValueError(f"TPEx prepost row {row_number} must be an object")
        symbol = str(row.get("SecuritiesCompanyCode") or "").strip()
        if not symbol:
            raise ValueError(f"TPEx prepost row {row_number} missing security code")
        date_value = row.get("ExRrightsExDividendDate")
        if not date_value:
            raise ValueError(f"TPEx prepost row {row_number} missing effective date")
        parsed.append({
            "market": "TPEx", "symbol": symbol,
            "name": str(row.get("CompanyName") or "").strip(),
            "effective_date": roc_date_to_iso(str(date_value).strip()),
            "event_type": "ex_right_dividend",
            "event_kind": str(row.get("ExRrightsExDividend") or "").strip(),
            "cash_dividend": _number(row.get("CashDividend"), "CashDividend") or 0.0,
            "stock_dividend_ratio": _number(row.get("StockDividendRatio"), "StockDividendRatio") or 0.0,
            "cash_increase_ratio": _number(row.get("SubscriptionRatioToNewSharesIssued"), "SubscriptionRatioToNewSharesIssued") or 0.0,
            "cash_increase_price": _number(row.get("SubscriptionPricePerShare"), "SubscriptionPricePerShare") or 0.0,
            "previous_close": None, "reference_price": None,
            "source_endpoint": "https://www.tpex.org.tw/openapi/v1/tpex_exright_prepost",
            "source_record_type": "official_upcoming_schedule",
            "raw_source_record": dict(row),
        })
    return parsed


def _tpex_result_date(value: Any) -> str:
    text = str(value or "").strip().replace("/", "")
    if len(text) == 7 and text.isdigit():
        return roc_date_to_iso(text)
    raise ValueError(f"invalid TPEx corporate-action ROC date: {value!r}")


def parse_tpex_exright_results(payload: Any) -> list[dict]:
    """Parse TPEx bulletin/exDailyQ official results with exchange reference prices."""
    if not isinstance(payload, dict):
        raise ValueError("TPEx exDailyQ response must be an object")
    status = str(payload.get("stat") or "").strip().lower()
    if status not in {"ok", "success"}:
        raise ValueError(f"TPEx exDailyQ response status is not OK: {status!r}")
    tables = payload.get("tables")
    if not isinstance(tables, list):
        raise ValueError("TPEx exDailyQ response is missing tables")
    table = next((item for item in tables if isinstance(item, dict) and item.get("fields") and item.get("data")), None)
    if table is None:
        raise ValueError("TPEx exDailyQ response has no populated result table")
    fields, data = table["fields"], table["data"]
    required = ["除權息日期", "代號", "除權息前收盤價", "除權息參考價", "權/息"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TPEx exDailyQ missing columns: {missing}")
    indexes = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, (list, tuple)) or len(row) < len(fields):
            raise ValueError(f"TPEx exDailyQ malformed row {row_number}")
        symbol = str(row[indexes["代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[indexes["除權息前收盤價"]], "previous_close", required=True)
        reference = _number(row[indexes["除權息參考價"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TPEx exDailyQ invalid prices in row {row_number}")
        parsed.append({
            "market": "TPEx", "symbol": symbol,
            "name": str(row[indexes["名稱"]]).strip() if "名稱" in indexes else "",
            "effective_date": _tpex_result_date(row[indexes["除權息日期"]]),
            "event_type": "ex_right_dividend",
            "event_kind": str(row[indexes["權/息"]]).strip(),
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.tpex.org.tw/www/zh-tw/bulletin/exDailyQ",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed

 
def parse_twse_capital_reduction_results(payload: Any) -> list[dict]:
    """Parse TWSE TWTAUU official capital-reduction resumption reference prices."""
    if not isinstance(payload, dict) or payload.get("stat") != "OK":
        raise ValueError("TWSE TWTAUU response status is not OK")
    fields, data = payload.get("fields"), payload.get("data")
    if not isinstance(fields, list) or not isinstance(data, list):
        raise ValueError("TWSE TWTAUU response is missing fields/data arrays")
    required = ["恢復買賣日期", "股票代號", "停止買賣前收盤價格",
                "恢復買賣參考價", "減資原因"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TWSE TWTAUU missing columns: {missing}")
    indexes = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, list) or len(row) < len(fields):
            raise ValueError(f"TWSE TWTAUU malformed row {row_number}")
        symbol = str(row[indexes["股票代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[indexes["停止買賣前收盤價格"]], "previous_close", required=True)
        reference = _number(row[indexes["恢復買賣參考價"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TWSE TWTAUU invalid prices in row {row_number}")
        parsed.append({
            "market": "TWSE", "symbol": symbol,
            "effective_date": _roc_chinese_date(row[indexes["恢復買賣日期"]]),
            "event_type": "capital_reduction",
            "event_kind": str(row[indexes["減資原因"]]).strip(),
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.twse.com.tw/rwd/zh/reducation/TWTAUU",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed


def parse_tpex_capital_reduction_results(payload: Any) -> list[dict]:
    """Parse TPEx bulletin/revivt official capital-reduction reference prices."""
    if not isinstance(payload, dict):
        raise ValueError("TPEx revivt response must be an object")
    status = str(payload.get("stat") or "").strip().lower()
    if status not in {"ok", "success"}:
        raise ValueError(f"TPEx revivt response status is not OK: {status!r}")
    tables = payload.get("tables")
    if not isinstance(tables, list):
        raise ValueError("TPEx revivt response is missing tables")
    table = next((item for item in tables if isinstance(item, dict)
                  and isinstance(item.get("fields"), list)
                  and isinstance(item.get("data"), list) and len(item["data"]) > 0), None)
    if table is None:
        table = next((item for item in tables if isinstance(item, dict)
                      and isinstance(item.get("fields"), list)
                      and isinstance(item.get("data"), list)), None)
    if table is None:
        raise ValueError("TPEx revivt response has no result table")
    fields, data = table["fields"], table["data"]
    required = ["恢復買賣日期", "股票代號", "最後交易日之收盤價格",
                "減資恢復買賣開始日參考價格", "減資原因"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TPEx revivt missing columns: {missing}")
    indexes = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, (list, tuple)) or len(row) < len(fields):
            raise ValueError(f"TPEx revivt malformed row {row_number}")
        symbol = str(row[indexes["股票代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[indexes["最後交易日之收盤價格"]], "previous_close", required=True)
        reference = _number(row[indexes["減資恢復買賣開始日參考價格"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TPEx revivt invalid prices in row {row_number}")
        parsed.append({
            "market": "TPEx", "symbol": symbol,
            "effective_date": _tpex_result_date(row[indexes["恢復買賣日期"]]),
            "event_type": "capital_reduction",
            "event_kind": str(row[indexes["減資原因"]]).strip(),
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.tpex.org.tw/www/zh-tw/bulletin/revivt",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed


def parse_tpex_par_value_change_results(payload: Any) -> list[dict]:
    """Parse TPEx bulletin/pvChgRslt official par-value change reference prices."""
    if not isinstance(payload, dict):
        raise ValueError("TPEx pvChgRslt response must be an object")
    status = str(payload.get("stat") or "").strip().lower()
    if status not in {"ok", "success"}:
        raise ValueError(f"TPEx pvChgRslt response status is not OK: {status!r}")
    tables = payload.get("tables")
    if not isinstance(tables, list):
        raise ValueError("TPEx pvChgRslt response is missing tables")
    table = next((item for item in tables if isinstance(item, dict)
                  and isinstance(item.get("fields"), list)
                  and isinstance(item.get("data"), list) and len(item["data"]) > 0), None)
    if table is None:
        table = next((item for item in tables if isinstance(item, dict)
                      and isinstance(item.get("fields"), list)
                      and isinstance(item.get("data"), list)), None)
    if table is None:
        raise ValueError("TPEx pvChgRslt response has no result table")
    fields, data = table["fields"], table["data"]
    required = ["恢復買賣日期", "證券代號", "最後交易日之收盤價格",
                "恢復買賣開始參考價"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TPEx pvChgRslt missing columns: {missing}")
    indexes = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, (list, tuple)) or len(row) < len(fields):
            raise ValueError(f"TPEx pvChgRslt malformed row {row_number}")
        symbol = str(row[indexes["證券代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[indexes["最後交易日之收盤價格"]], "previous_close", required=True)
        reference = _number(row[indexes["恢復買賣開始參考價"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TPEx pvChgRslt invalid prices in row {row_number}")
        parsed.append({
            "market": "TPEx", "symbol": symbol,
            "effective_date": _tpex_result_date(row[indexes["恢復買賣日期"]]),
            "event_type": "par_value_change",
            "event_kind": "par_value_change",
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.tpex.org.tw/www/zh-tw/bulletin/pvChgRslt",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed


def parse_twse_par_value_change_results(payload: Any) -> list[dict]:
    """Parse TWSE TWTB8U official par-value change resumption reference prices."""
    if not isinstance(payload, dict) or payload.get("stat") != "OK":
        raise ValueError("TWSE TWTB8U response status is not OK")
    fields, data = payload.get("fields"), payload.get("data")
    if not isinstance(fields, list) or not isinstance(data, list):
        raise ValueError("TWSE TWTB8U response is missing fields/data arrays")
    required = ["恢復買賣日期", "股票代號", "停止買賣前收盤價格", "恢復買賣參考價"]
    missing = [name for name in required if name not in fields]
    if missing:
        raise ValueError(f"TWSE TWTB8U missing columns: {missing}")
    indexes = {name: fields.index(name) for name in fields}
    parsed = []
    for row_number, row in enumerate(data):
        if not isinstance(row, list) or len(row) < len(fields):
            raise ValueError(f"TWSE TWTB8U malformed row {row_number}")
        symbol = str(row[indexes["股票代號"]]).strip()
        if not symbol:
            continue
        previous = _number(row[indexes["停止買賣前收盤價格"]], "previous_close", required=True)
        reference = _number(row[indexes["恢復買賣參考價"]], "reference_price", required=True)
        if previous <= 0 or reference <= 0:
            raise ValueError(f"TWSE TWTB8U invalid prices in row {row_number}")
        parsed.append({
            "market": "TWSE", "symbol": symbol,
            "effective_date": _roc_chinese_date(row[indexes["恢復買賣日期"]]),
            "event_type": "par_value_change",
            "event_kind": "par_value_change",
            "previous_close": previous, "reference_price": reference,
            "adjustment_factor": reference / previous,
            "source_endpoint": "https://www.twse.com.tw/rwd/zh/change/TWTB8U",
            "source_record_type": "official_daily_result",
            "raw_source_record": dict(zip(fields, row)),
        })
    return parsed
