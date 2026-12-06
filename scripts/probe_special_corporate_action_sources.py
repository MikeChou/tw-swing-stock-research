"""Probe official TWSE/TPEx special corporate-action result sources.

This is a discovery/coverage probe only. It does not generate adjustment factors.
"""
from __future__ import annotations
import json
from urllib.parse import quote
from tw_swing.collector import fetch_json

START = "2023-06-01"
END = "2026-12-06"

SOURCES = {
    "twse_tw tauu_typo_path": "https://www.twse.com.tw/rwd/zh/reducation/TWTAUU?startDate=20230601&endDate=20261206&response=json",
    "twse_tw tauu_announcement_path": "https://www.twse.com.tw/rwd/zh/announcement/reduction/TWTAUU?startDate=20230601&endDate=20261206&response=json",
    "twse_tw tauu_legacy_path": "https://www.twse.com.tw/exchangeReport/TWTAUU?startDate=20230601&endDate=20261206&response=json",
    "tpex_revivt": "https://www.tpex.org.tw/www/zh-tw/bulletin/revivt?startDate=2023%2F06%2F01&endDate=2026%2F12%2F06&response=json",
    "tpex_etf_split": "https://www.tpex.org.tw/www/zh-tw/bulletin/etfSplitRslt?startDate=2023%2F06%2F01&endDate=2026%2F12%2F06&response=json",
    "tpex_etf_reverse_split": "https://www.tpex.org.tw/www/zh-tw/bulletin/etfRvsRslt?startDate=2023%2F06%2F01&endDate=2026%2F12%2F06&response=json",
    "twse_par_value_change": "https://www.twse.com.tw/rwd/zh/announcement/change/TWTB8U?startDate=20230601&endDate=20261206&response=json",
    "twse_par_value_change_short_path": "https://www.twse.com.tw/rwd/zh/change/TWTB8U?startDate=20230601&endDate=20261206&response=json",
    "twse_par_value_change_legacy": "https://www.twse.com.tw/exchangeReport/TWTB8U?startDate=20230601&endDate=20261206&response=json",
    "twse_par_value_change_announcement": "https://www.twse.com.tw/rwd/zh/announcement/TWTB8U?startDate=20230601&endDate=20261206&response=json",
    "tpex_par_value_change": "https://www.tpex.org.tw/www/zh-tw/bulletin/pvChgRslt?startDate=2023%2F06%2F01&endDate=2026%2F12%2F06&response=json",
}


def _tables(payload):
    if isinstance(payload, dict) and isinstance(payload.get("tables"), list):
        return [t for t in payload["tables"] if isinstance(t, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("fields"), list):
        return [{"title": "root", "fields": payload.get("fields"), "data": payload.get("data", [])}]
    return []


def _summarize(payload):
    result = {"status": payload.get("stat") if isinstance(payload, dict) else None,
              "date": payload.get("date") if isinstance(payload, dict) else None,
              "tables": []}
    for table in _tables(payload):
        fields, data = table.get("fields") or [], table.get("data") or []
        fields = [str(field) for field in fields]
        matches = []
        code_index = next((fields.index(name) for name in
                           ("股票代號", "代號", "證券代號", "SecuritiesCompanyCode")
                           if name in fields), None)
        if code_index is not None:
            for row in data:
                if isinstance(row, (list, tuple)) and len(row) > code_index:
                    if str(row[code_index]).strip() in {"2330", "3105"}:
                        matches.append(row)
        result["tables"].append({
            "title": table.get("title", ""),
            "fields": fields,
            "row_count": len(data),
            "target_symbol_rows": matches,
            "sample_rows": data[:2],
        })
    return result


def main():
    report = {"query_range": [START, END], "sources": {}}
    for name, url in SOURCES.items():
        try:
            payload = fetch_json(url)
            report["sources"][name] = {
                "url": url, "fetch": "success", "summary": _summarize(payload)
            }
        except Exception as exc:
            report["sources"][name] = {
                "url": url, "fetch": "failed",
                "error": type(exc).__name__ + ": " + str(exc)
            }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not any(item.get("fetch") == "success" for item in report["sources"].values()):
        raise SystemExit("all special corporate-action source probes failed")


if __name__ == "__main__":
    main()
