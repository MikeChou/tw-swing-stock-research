"""Official daily benchmark index adapters for TWSE and TPEx."""
from __future__ import annotations
import hashlib, json
from datetime import date
from urllib.parse import urlencode
from .collector import fetch_json
from .sources import roc_date_to_iso

TWSE_INDEX_URL = "https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX"
TPEX_INDEX_URL = "https://www.tpex.org.tw/www/zh-tw/afterTrading/indexSummary"

def _number(value):
    text = str(value if value is not None else "").strip().replace(",", "")
    if not text or text in {"-", "--", "X"}: return None
    try: return float(text)
    except (TypeError, ValueError): return None

def _iso_date(value):
    text = str(value or "").strip().replace("/", "").replace("-", "")
    if len(text) == 7 and text.isdigit(): return roc_date_to_iso(text)
    if len(text) == 8 and text.isdigit(): return f"{text[:4]}-{text[4:6]}-{text[6:]}"
    raise ValueError(f"unsupported index date format: {value!r}")

def _hash(payload):
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()

def parse_twse_index_day(payload, requested_date):
    if not isinstance(payload, dict) or payload.get("stat") != "OK":
        raise ValueError("TWSE MI_INDEX response status is not OK")
    actual = _iso_date(payload.get("date"))
    if actual != requested_date: raise ValueError(f"TWSE index date mismatch: requested {requested_date}, received {actual}")
    tables = payload.get("tables")
    if not isinstance(tables, list): raise ValueError("TWSE MI_INDEX missing tables")
    targets = [
        ("價格指數(臺灣證券交易所)", "指數", "發行量加權股價指數", "price"),
        ("報酬指數(臺灣證券交易所)", "報酬指數", "發行量加權股價報酬指數", "total_return"),
    ]
    result, digest = [], _hash(payload)
    for title, name_field, label, index_type in targets:
        table = next((t for t in tables if isinstance(t, dict) and title in str(t.get("title") or "")), None)
        if table is None: raise ValueError(f"TWSE MI_INDEX missing table: {title}")
        fields, data = table.get("fields") or [], table.get("data") or []
        try: name_i, close_i = fields.index(name_field), fields.index("收盤指數")
        except ValueError as exc: raise ValueError(f"TWSE MI_INDEX missing expected columns in {title}") from exc
        row = next((r for r in data if isinstance(r, (list, tuple)) and len(r) > max(name_i, close_i) and str(r[name_i]).strip() == label), None)
        if row is None: raise ValueError(f"TWSE MI_INDEX missing benchmark row: {label}")
        close = _number(row[close_i])
        if close is None or close <= 0: raise ValueError(f"TWSE MI_INDEX invalid close: {label}")
        result.append({"market":"TWSE","index_code":"TAIEX","index_type":index_type,"trade_date":actual,
            "close":close,"price_adjustment":"total_return_index" if index_type == "total_return" else "index_level",
            "source_endpoint":TWSE_INDEX_URL,"source_payload_sha256":digest,"raw_source_record":list(row)})
    return result

def parse_tpex_index_day(payload, requested_date):
    if not isinstance(payload, dict) or not str(payload.get("stat") or "").strip():
        raise ValueError("TPEx indexSummary response has no status")
    actual = _iso_date(payload.get("date"))
    if actual != requested_date: raise ValueError(f"TPEx index date mismatch: requested {requested_date}, received {actual}")
    tables = payload.get("tables")
    if not isinstance(tables, list): raise ValueError("TPEx indexSummary missing tables")
    result, digest = [], _hash(payload)
    for name_field, index_type in (("指數", "price"), ("報酬指數", "total_return")):
        table = next((t for t in tables if isinstance(t, dict) and name_field in (t.get("fields") or [])), None)
        if table is None: raise ValueError(f"TPEx indexSummary missing {name_field} table")
        fields, data = table.get("fields") or [], table.get("data") or []
        try: name_i, close_i = fields.index(name_field), fields.index("收市指數")
        except ValueError as exc: raise ValueError("TPEx indexSummary missing expected columns") from exc
        row = next((r for r in data if isinstance(r, (list, tuple)) and len(r) > max(name_i, close_i) and str(r[name_i]).strip() == "櫃買指數"), None)
        if row is None: raise ValueError(f"TPEx indexSummary missing OTC benchmark {index_type}")
        close = _number(row[close_i])
        if close is None or close <= 0: raise ValueError("TPEx indexSummary invalid benchmark close")
        result.append({"market":"TPEx","index_code":"OTC_INDEX","index_type":index_type,"trade_date":actual,
            "close":close,"price_adjustment":"total_return_index" if index_type == "total_return" else "index_level",
            "source_endpoint":TPEX_INDEX_URL,"source_payload_sha256":digest,"raw_source_record":list(row)})
    return result

def fetch_twse_index_day(trade_date):
    day = date.fromisoformat(trade_date)
    url = TWSE_INDEX_URL + "?" + urlencode({"date":day.strftime("%Y%m%d"),"type":"IND","response":"json"})
    return parse_twse_index_day(fetch_json(url), trade_date)

def fetch_tpex_index_day(trade_date):
    day = date.fromisoformat(trade_date)
    url = TPEX_INDEX_URL + "?" + urlencode({"date":day.strftime("%Y/%m/%d"),"response":"json"})
    return parse_tpex_index_day(fetch_json(url), trade_date)

def fetch_benchmark_index_day(trade_date):
    markets, errors = {}, {}
    for market, fetcher in (("TWSE", fetch_twse_index_day), ("TPEx", fetch_tpex_index_day)):
        try: markets[market] = fetcher(trade_date)
        except Exception as exc: errors[market] = f"{type(exc).__name__}: {exc}"
    return {"trade_date":trade_date,"markets":markets,"errors":errors}
