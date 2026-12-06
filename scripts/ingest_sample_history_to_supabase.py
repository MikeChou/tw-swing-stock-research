"""Upload the bounded 2330/3105 price and benchmark sample into private Supabase tables.

This is an opt-in GitHub Actions ingestion step. Secrets are never printed.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from tw_swing.security_master import collect_security_masters
from tw_swing.supabase_store import SupabaseRestStore

SAMPLE = {("TWSE", "2330"), ("TPEx", "3105")}


def read_prices(path: Path, captured_at: str) -> list[dict]:
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM historical_prices ORDER BY market,symbol,trade_date").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        if (item["market"], item["symbol"]) not in SAMPLE:
            raise ValueError(f"unexpected security in sample database: {item['market']} {item['symbol']}")
        item.pop("price_adjustment", None)  # Not a column in public.daily_prices.
        item["captured_at"] = captured_at
        result.append(item)
    if not result:
        raise ValueError("historical price database is empty")
    return result


def read_indices(path: Path, captured_at: str) -> list[dict]:
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM index_history_records ORDER BY market,index_code,index_type,trade_date").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["raw_source_record"] = json.loads(item.pop("raw_source_record_json"))
        # Preserve the source capture timestamp; use fallback only if absent.
        item["captured_at"] = item.get("captured_at") or captured_at
        result.append(item)
    if not result:
        raise ValueError("benchmark index database is empty")
    return result


def read_sample_master() -> list[dict]:
    collected = collect_security_masters()
    if not collected.get("complete_security_master"):
        raise RuntimeError("both official security master sources must succeed before ingestion")
    stamp = collected["collected_at"]
    rows = []
    for market, data in collected["markets"].items():
        for row in data["rows"]:
            if (market, row["symbol"]) in SAMPLE:
                rows.append({
                    "market": market,
                    "symbol": row["symbol"],
                    "name": row["name"],
                    "company_name": row["company_name"],
                    "industry_code": row["industry_code"],
                    "industry_name": row["industry_name"],
                    "industry_dictionary_version": row["industry_dictionary_version"],
                    "instrument_type": row["instrument_type"],
                    "listing_status": row["listing_status"],
                    "listing_date": row["listing_date"],
                    "source_report_date": row["source_report_date"],
                    "source_endpoint": row["source_endpoint"],
                    "captured_at": stamp,
                    "raw_payload": row,
                })
    if {(r["market"], r["symbol"]) for r in rows} != SAMPLE:
        raise RuntimeError("official security master did not return both sample securities")
    return rows


def count_rows(base_url: str, key: str, table: str, filters: dict) -> int:
    query = {"select": "*", **filters}
    url = f"{base_url.rstrip('/')}/rest/v1/{table}?{urlencode(query)}"
    request = Request(url, headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Prefer": "count=exact",
        "Range": "0-0",
    })
    with urlopen(request, timeout=30) as response:
        content_range = response.headers.get("Content-Range", "")
        if "/" not in content_range:
            raise RuntimeError(f"missing exact count header for {table}")
        total = content_range.rsplit("/", 1)[1]
        if total == "*":
            raise RuntimeError(f"server did not provide exact count for {table}")
        return int(total)


def date_edge(base_url: str, key: str, table: str, filters: dict, order: str) -> str:
    query = {"select": "trade_date", **filters, "order": order, "limit": "1"}
    url = f"{base_url.rstrip('/')}/rest/v1/{table}?{urlencode(query)}"
    request = Request(url, headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
    })
    with urlopen(request, timeout=30) as response:
        rows = json.loads(response.read().decode("utf-8"))
    if not rows:
        raise RuntimeError(f"no rows returned when verifying {table}")
    return rows[0]["trade_date"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prices-db", type=Path, required=True)
    parser.add_argument("--index-db", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("artifacts/supabase_sample_ingestion_report.json"))
    args = parser.parse_args()

    store = SupabaseRestStore.from_env()
    base_url = os.environ["SUPABASE_URL"].strip()
    secret = (os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    captured_at = datetime.now(timezone.utc).isoformat()

    masters = read_sample_master()
    prices = read_prices(args.prices_db, captured_at)
    indices = read_indices(args.index_db, captured_at)

    price_keys = {(r["market"], r["symbol"]) for r in prices}
    if price_keys != SAMPLE:
        raise RuntimeError(f"sample price universe mismatch: {sorted(price_keys)}")
    master_result = store.upsert("stock_master", masters, batch_size=100)
    for row in masters:
        filters = {"market": f"eq.{row['market']}", "symbol": f"eq.{row['symbol']}"}
        if count_rows(base_url, secret, "stock_master", filters) != 1:
            raise RuntimeError(f"stock master verification failed for {row['market']} {row['symbol']}")
    price_result = store.upsert("daily_prices", prices, batch_size=500)
    index_result = store.insert_append_only("index_history_records", indices, batch_size=500)

    checks = {}
    for market, symbol in sorted(SAMPLE):
        expected = [r["trade_date"] for r in prices if r["market"] == market and r["symbol"] == symbol]
        filters = {"market": f"eq.{market}", "symbol": f"eq.{symbol}"}
        actual_count = count_rows(base_url, secret, "daily_prices", filters)
        first_date = date_edge(base_url, secret, "daily_prices", filters, "trade_date.asc")
        last_date = date_edge(base_url, secret, "daily_prices", filters, "trade_date.desc")
        if actual_count != len(expected) or first_date != min(expected) or last_date != max(expected):
            raise RuntimeError(f"daily price verification failed for {market} {symbol}")
        checks[f"{market}:{symbol}"] = {
            "expected_rows": len(expected), "actual_rows": actual_count,
            "first_trade_date": first_date, "last_trade_date": last_date,
            "status": "passed",
        }

    index_checks = {}
    for market, code, kind in sorted({(r["market"], r["index_code"], r["index_type"]) for r in indices}):
        expected = [r["trade_date"] for r in indices if r["market"] == market and r["index_code"] == code and r["index_type"] == kind]
        filters = {"market": f"eq.{market}", "index_code": f"eq.{code}", "index_type": f"eq.{kind}"}
        actual_count = count_rows(base_url, secret, "index_history_records", filters)
        if actual_count < len(set(expected)):
            raise RuntimeError(f"benchmark verification count too low for {market} {code} {kind}")
        index_checks[f"{market}:{code}:{kind}"] = {
            "expected_unique_dates": len(set(expected)), "actual_cloud_rows": actual_count,
            "first_trade_date": min(expected), "last_trade_date": max(expected),
            "status": "passed",
        }

    report = {
        "captured_at": captured_at,
        "scope": "bounded sample only; TWSE 2330 and TPEx 3105",
        "master": {"rows": len(masters), "write": master_result},
        "daily_prices": {"rows": len(prices), "write": price_result, "verification": checks},
        "benchmark_indices": {"rows": len(indices), "write": index_result, "verification": index_checks},
        "event_history_completeness": "not_certified",
        "overall_status": "passed",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
