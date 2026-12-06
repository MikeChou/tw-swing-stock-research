#!/usr/bin/env python3
"""Read-only discovery probe for official TPEx market-status sources.

Fetches the public Swagger document and the public altered-status HTML page.
It only issues GET requests. It does not submit forms or write to any database.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SWAGGER_URL = "https://www.tpex.org.tw/openapi/swagger.json"
ALTERED_URL = "https://www.tpex.org.tw/zh-tw/mainboard/trading/info/altered.html"
T89_URL = "https://www.tpex.org.tw/zh-tw/mainboard/trading/day-trading/securities/change.html"
TARGETS = ("tpex_cmode", "tpex_spendi_history", "tpex_spendi_today")
MAX_BYTES = 10 * 1024 * 1024


def get(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "tw-swing-stock-research-readonly-probe/1.0",
                 "Accept": "application/json,text/html,*/*"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError(f"response exceeded {MAX_BYTES} bytes: {url}")
            return {
                "url": url,
                "status": response.status,
                "content_type": response.headers.get("Content-Type"),
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "body": body,
            }
    except (urllib.error.URLError, TimeoutError) as exc:
        return {"url": url, "error": str(exc)}


def compact_schema(schema):
    if not isinstance(schema, dict):
        return schema
    return {k: schema[k] for k in ("type", "format", "description", "enum", "default", "example")
            if k in schema}


def main() -> int:
    report = {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "policy": "GET only; no form submission; no database writes",
        "swagger": {},
        "operations": {},
        "altered_page": {},
    }

    spec_result = get(SWAGGER_URL)
    report["swagger"] = {k: v for k, v in spec_result.items() if k != "body"}
    if "body" in spec_result:
        try:
            spec = json.loads(spec_result["body"].decode("utf-8-sig"))
        except Exception as exc:
            report["swagger"]["json_error"] = str(exc)
            spec = None
        if isinstance(spec, dict):
            servers = spec.get("servers") or []
            base_url = servers[0].get("url", "").rstrip("/") if servers else ""
            paths = spec.get("paths") or {}
            for path, methods in paths.items():
                for method, operation in (methods or {}).items():
                    if method.lower() != "get" or not isinstance(operation, dict):
                        continue
                    searchable = " ".join(str(operation.get(k, "")) for k in ("operationId", "summary", "description"))
                    matches = [target for target in TARGETS if target.lower() in searchable.lower()]
                    if not matches:
                        # Some Swagger docs expose operation IDs only in the path.
                        matches = [target for target in TARGETS if target.lower() in str(path).lower()]
                    if not matches:
                        continue
                    parameters = []
                    required = []
                    for param in operation.get("parameters", []) or []:
                        item = {
                            "name": param.get("name"),
                            "in": param.get("in"),
                            "required": bool(param.get("required")),
                            "schema": compact_schema(param.get("schema")),
                            "description": param.get("description"),
                        }
                        parameters.append(item)
                        if item["required"]:
                            required.append(item["name"])
                    item = {
                        "operation_id": operation.get("operationId"),
                        "summary": operation.get("summary"),
                        "path": path,
                        "base_url": base_url,
                        "parameters": parameters,
                        "responses": list((operation.get("responses") or {}).keys()),
                        "required_parameters": required,
                    }
                    # Probe a real endpoint only when no required parameters are declared.
                    if base_url and not required:
                        endpoint = urllib.parse.urljoin(base_url + "/", path.lstrip("/"))
                        result = get(endpoint)
                        item["no_parameter_probe"] = {k: v for k, v in result.items() if k != "body"}
                        if "body" in result:
                            raw = result["body"]
                            try:
                                payload = json.loads(raw.decode("utf-8-sig"))
                                item["payload_type"] = type(payload).__name__
                                if isinstance(payload, list):
                                    item["row_count"] = len(payload)
                                    item["sample_keys"] = sorted(payload[0].keys()) if payload and isinstance(payload[0], dict) else []
                                    item["sample_row"] = payload[0] if payload and isinstance(payload[0], dict) else None
                                elif isinstance(payload, dict):
                                    item["payload_keys"] = sorted(payload.keys())
                                    item["payload_preview"] = payload
                            except Exception:
                                item["payload_preview"] = raw[:1000].decode("utf-8", "replace")
                    report["operations"][matches[0]] = item

    page = get(ALTERED_URL)
    report["altered_page"] = {k: v for k, v in page.items() if k != "body"}
    if "body" in page:
        html = page["body"].decode("utf-8", "replace")
        forms = []
        for form in re.findall(r"<form\b[^>]*>.*?</form>", html, flags=re.I | re.S):
            forms.append({
                "attributes": re.search(r"<form\b([^>]*)>", form, flags=re.I).group(1),
                "inputs": re.findall(r"<input\b[^>]*>", form, flags=re.I)[:50],
                "select_names": re.findall(r"<select\b[^>]*name=[\"']?([\w-]+)", form, flags=re.I),
            })
        report["altered_page"]["forms"] = forms
        report["altered_page"]["script_sources"] = re.findall(
            r"<script[^>]+src=[\"']([^\"']+)", html, flags=re.I
        )[:50]
        report["altered_page"]["text_preview"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))[:2000]

    # Follow first-party scripts referenced by the altered page to discover its public GET data route.
    for src in report.get("altered_page", {}).get("script_sources", []):
        if not any(name in src for name in ("tables.js", "global.js", "main.js")):
            continue
        script_url = urllib.parse.urljoin(ALTERED_URL, src)
        js = get(script_url)
        js_item = {k: v for k, v in js.items() if k != "body"}
        if "body" in js:
            js_text = js["body"].decode("utf-8", "replace")
            needles = ("API_PATTERN", "afterTrading/chtm", "trading/cmode", "startDate", "endDate", "dateStart", "dateEnd", "tables.init", "download", "csv")
            excerpts = []
            for needle in needles:
                at = js_text.find(needle)
                if at >= 0:
                    excerpts.append({"needle": needle, "excerpt": js_text[max(0, at-350):at+900]})
            js_item["excerpts"] = excerpts
        report["altered_page"].setdefault("first_party_scripts", []).append(js_item)

    # The page's inline initializer exposes API_PATTERN + action=afterTrading/chtm.
    # Probe both Gregorian and ROC date representations using GET only.
    candidate_base = "https://www.tpex.org.tw/www/zh-tw/afterTrading/chtm"
    candidates = []
    for date_value in ("20261204", "20251204", "20241204", "20231204"):
        candidate_url = candidate_base + "?" + urllib.parse.urlencode({"date": date_value, "response": "json"})
        result = get(candidate_url)
        item = {k: v for k, v in result.items() if k != "body"}
        if "body" in result:
            raw = result["body"]
            try:
                payload = json.loads(raw.decode("utf-8-sig"))
                item["payload_type"] = type(payload).__name__
                if isinstance(payload, dict):
                    item["payload_keys"] = sorted(payload.keys())
                    item["payload_preview"] = payload
                elif isinstance(payload, list):
                    item["row_count"] = len(payload)
                    item["sample_row"] = payload[0] if payload else None
            except Exception:
                item["body_preview"] = raw[:1200].decode("utf-8", "replace")
        candidates.append(item)
    report["altered_page"]["candidate_data_probes"] = candidates

    # The official page links to a separate T89 history query; inspect its form without submitting it.
    t89 = get(T89_URL)
    t89_item = {k: v for k, v in t89.items() if k != "body"}
    if "body" in t89:
        t89_html = t89["body"].decode("utf-8", "replace")
        t89_item["forms"] = [
            {
                "attributes": re.search(r"<form\\b([^>]*)>", form, flags=re.I).group(1),
                "inputs": re.findall(r"<input\\b[^>]*>", form, flags=re.I)[:50],
                "select_names": re.findall(r"<select\\b[^>]*name=[\\\"']?([\\w-]+)", form, flags=re.I),
            }
            for form in re.findall(r"<form\\b[^>]*>.*?</form>", t89_html, flags=re.I | re.S)
        ]
        t89_item["script_sources"] = re.findall(r"<script[^>]+src=[\\\"']([^\\\"']+)", t89_html, flags=re.I)[:50]
        t89_item["text_preview"] = re.sub(r"\\s+", " ", re.sub(r"<[^>]+>", " ", t89_html))[:1800]
    report["t89_history_page"] = t89_item

    # Probe the linked T89 date-range route with documented candidate parameter names.
    t89_candidates = []
    t89_endpoint = "https://www.tpex.org.tw/www/zh-tw/trading/cmode"
    for params in (
        {"startDate": "20260401", "endDate": "20261204", "response": "json"},
        {"startDate": "115/04/01", "endDate": "115/12/04", "response": "json"},
    ):
        candidate_url = t89_endpoint + "?" + urllib.parse.urlencode(params)
        result = get(candidate_url)
        item = {k: v for k, v in result.items() if k != "body"}
        if "body" in result:
            raw = result["body"]
            try:
                payload = json.loads(raw.decode("utf-8-sig"))
                item["payload_type"] = type(payload).__name__
                if isinstance(payload, dict):
                    item["payload_keys"] = sorted(payload.keys())
                    item["response_date"] = payload.get("date")
                    tables = payload.get("tables") or []
                    if tables:
                        item["table_date"] = tables[0].get("date")
                        item["row_count"] = tables[0].get("totalCount", len(tables[0].get("data", [])))
                        item["fields"] = tables[0].get("fields", [])
                elif isinstance(payload, list):
                    item["row_count"] = len(payload)
            except Exception:
                item["body_preview"] = raw[:1000].decode("utf-8", "replace")
        t89_candidates.append(item)
    report["t89_history_page"]["candidate_data_probes"] = t89_candidates

    Path("artifacts").mkdir(exist_ok=True)
    out = Path("artifacts/tpex_market_status_probe.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
