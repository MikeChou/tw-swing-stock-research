"""Resumable monthly TWSE/TPEx history backfill from a two-column CSV.

CSV header: market,symbol. This script is intentionally opt-in and sequential;
it never starts a full-universe backfill unless explicitly invoked.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tw_swing.backfill import checkpoint_key, iter_months
from tw_swing.historical_prices import fetch_twse_monthly_history, fetch_tpex_monthly_history
from tw_swing.historical_store import HistoricalPriceStore


def load_universe(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not {"market", "symbol"}.issubset(reader.fieldnames):
            raise ValueError("universe CSV must contain market,symbol headers")
        items = []
        seen = set()
        for row in reader:
            market = (row.get("market") or "").strip()
            symbol = (row.get("symbol") or "").strip()
            if market not in {"TWSE", "TPEx"} or not symbol:
                raise ValueError(f"invalid universe row: {row}")
            key = (market, symbol)
            if key not in seen:
                items.append({"market": market, "symbol": symbol})
                seen.add(key)
    if not items:
        raise ValueError("universe CSV contains no securities")
    return items


def read_checkpoint(path: Path) -> dict:
    if not path.exists():
        return {"completed": {}, "failures": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("completed"), dict):
        raise ValueError("invalid checkpoint file")
    data.setdefault("failures", {})
    return data


def write_checkpoint(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def fetch_month(market: str, symbol: str, year_month: str) -> list[dict]:
    if market == "TWSE":
        return fetch_twse_monthly_history(symbol, year_month)
    return fetch_tpex_monthly_history(symbol, year_month)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--universe", required=True, type=Path, help="CSV with market,symbol")
    parser.add_argument("--start-month", required=True, help="Inclusive YYYY-MM")
    parser.add_argument("--end-month", required=True, help="Inclusive YYYY-MM")
    parser.add_argument("--db", type=Path, default=Path("data/historical_prices.sqlite"))
    parser.add_argument("--checkpoint", type=Path, default=Path("data/backfill_checkpoint.json"))
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--delay-seconds", type=float, default=1.0, help="Minimum pause after each security-month request")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.retries < 1 or args.retries > 5:
        parser.error("--retries must be between 1 and 5")
    if args.delay_seconds < 0:
        parser.error("--delay-seconds must be non-negative")

    universe = load_universe(args.universe)
    months = iter_months(args.start_month, args.end_month)
    tasks = [(item["market"], item["symbol"], month)
             for item in universe for month in months]
    if args.dry_run:
        print(json.dumps({
            "dry_run": True, "security_count": len(universe),
            "month_count": len(months), "task_count": len(tasks),
            "first_tasks": tasks[:10], "last_tasks": tasks[-10:],
        }, ensure_ascii=False, indent=2))
        return 0

    checkpoint = read_checkpoint(args.checkpoint)
    store = HistoricalPriceStore(args.db)
    counts = {"skipped": 0, "completed": 0, "failed": 0, "rows_inserted": 0, "rows_updated": 0}
    for market, symbol, month in tasks:
        key = checkpoint_key(market, symbol, month)
        if key in checkpoint["completed"]:
            counts["skipped"] += 1
            continue
        last_error = None
        for attempt in range(1, args.retries + 1):
            try:
                rows = fetch_month(market, symbol, month)
                if not rows:
                    raise RuntimeError("official endpoint returned no rows")
                result = store.upsert_rows(rows)
                checkpoint["completed"][key] = {
                    "row_count": result["processed"],
                    "stored_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                }
                checkpoint["failures"].pop(key, None)
                counts["completed"] += 1
                counts["rows_inserted"] += result["inserted"]
                counts["rows_updated"] += result["updated"]
                last_error = None
                break
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < args.retries:
                    time.sleep(min(2 ** (attempt - 1), 8))
        if last_error:
            checkpoint["failures"][key] = {
                "error": last_error,
                "attempts": args.retries,
                "failed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
            counts["failed"] += 1
        write_checkpoint(args.checkpoint, checkpoint)
        time.sleep(args.delay_seconds)

    print(json.dumps({
        "database": str(args.db), "checkpoint": str(args.checkpoint),
        "task_count": len(tasks), "counts": counts,
        "coverage": store.coverage(),
    }, ensure_ascii=False, indent=2))
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
