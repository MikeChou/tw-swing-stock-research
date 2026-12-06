"""Probe official exchange corporate-action datasets without assuming their schemas."""
from __future__ import annotations
import json
from tw_swing.collector import fetch_json

SOURCES = {
    "TWSE_dividend_distribution": "https://openapi.twse.com.tw/v1/opendata/t187ap45_L",
    "TWSE_exright_prepost": "https://openapi.twse.com.tw/v1/exchangeReport/TWT48U_ALL",
    "TWSE_exright_daily_2023Q4_2024Q1": "https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20231201&endDate=20240331&response=json",
    "TPEx_exright_results_2023Q4_2024Q1": "https://www.tpex.org.tw/www/zh-tw/bulletin/exDailyQ?startDate=2023%2F01%2F01&endDate=2026%2F12%2F06&response=json",
    "TPEx_exright_daily": "https://www.tpex.org.tw/openapi/v1/tpex_exright_daily",
    "TPEx_exright_prepost": "https://www.tpex.org.tw/openapi/v1/tpex_exright_prepost",
}

def describe(name: str, url: str) -> dict:
    payload = fetch_json(url)
    if isinstance(payload, list):
        rows = [row for row in payload if isinstance(row, dict)]
        return {"source": name, "url": url, "payload_type": "array", "row_count": len(payload),
                "object_row_count": len(rows), "field_names": sorted(rows[0].keys()) if rows else [],
                "sample": rows[0] if rows else None}
    if isinstance(payload, dict):
        result = {"source": name, "url": url, "payload_type": "object",
                  "top_level_keys": sorted(payload.keys()), "sample": payload}
        if name == "TPEx_exright_results_2023Q4_2024Q1":
            tables = payload.get("tables") or []
            table = next((item for item in tables if isinstance(item, dict) and item.get("fields")), None)
            if table:
                fields, rows = table.get("fields") or [], table.get("data") or []
                code_index = fields.index("代號") if "代號" in fields else None
                result["symbol_3105_rows"] = [row for row in rows if code_index is not None and len(row) > code_index and str(row[code_index]).strip() == "3105"]
                result["symbol_3105_count"] = len(result["symbol_3105_rows"])
        return result
    return {"source": name, "url": url, "payload_type": type(payload).__name__}

def main() -> None:
    result = {"sources": [], "errors": {}}
    for name, url in SOURCES.items():
        try:
            result["sources"].append(describe(name, url))
        except Exception as exc:
            result["errors"][name] = f"{type(exc).__name__}: {exc}"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["sources"]:
        raise SystemExit("No official corporate-action source responded successfully")

if __name__ == "__main__":
    main()