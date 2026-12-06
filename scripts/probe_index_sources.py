"""Probe official TWSE and TPEx index sources; record schemas before integration."""
from __future__ import annotations
import json
from pathlib import Path
from tw_swing.collector import fetch_json

TWSE_DATE = "20261204"
TPEX_DATE = "2026/12/04"
SOURCES = {
    "TWSE_MI_INDEX_historical_day": (
        "https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX"
        f"?date={TWSE_DATE}&type=IND&response=json"
    ),
    "TPEx_indexSummary_historical_day": (
        "https://www.tpex.org.tw/www/zh-tw/afterTrading/indexSummary"
        f"?date={TPEX_DATE}&response=json"
    ),
    "TPEx_tpex_index_openapi": "https://www.tpex.org.tw/openapi/v1/tpex_index",
}

def _describe(name, url):
    payload = fetch_json(url)
    result = {"source": name, "url": url, "payload_type": type(payload).__name__}
    if isinstance(payload, list):
        rows = [row for row in payload if isinstance(row, dict)]
        result.update({"row_count": len(payload), "object_row_count": len(rows),
                       "field_names": sorted(rows[0].keys()) if rows else [],
                       "sample": rows[0] if rows else None})
    elif isinstance(payload, dict):
        result["top_level_keys"] = sorted(payload.keys())
        tables = payload.get("tables")
        if isinstance(tables, list):
            result["tables"] = []
            for table in tables:
                if not isinstance(table, dict):
                    continue
                data = table.get("data") or []
                fields = table.get("fields") or []
                label_index = 0 if fields else None
                selected = [row for row in data if isinstance(row, list) and label_index is not None
                            and any(token in str(row[label_index]) for token in
                                    ("發行量加權", "加權股價", "櫃買指數", "TAIEX"))]
                result["tables"].append({
                    "title": table.get("title"), "fields": fields,
                    "row_count": len(data), "sample": data[0] if data else None,
                    "benchmark_rows": selected,
                })
        else:
            result["sample"] = payload
    return result

def main():
    report = {"probe_date": "2026-12-04", "sources": [], "errors": {}}
    for name, url in SOURCES.items():
        try:
            report["sources"].append(_describe(name, url))
        except Exception as exc:
            report["errors"][name] = f"{type(exc).__name__}: {exc}"
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/index_source_probe.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["sources"]:
        raise SystemExit("No official index source responded successfully")

if __name__ == "__main__":
    main()
