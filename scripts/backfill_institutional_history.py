"""Backfill recent official institutional snapshots into Supabase with per-market success markers."""
from __future__ import annotations

import argparse
import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from tw_swing.supabase_store import SupabaseRestStore
from capture_institutional_snapshot import collect_both_markets, TPEX, TWSE


def candidate_dates(calendar_days: int):
    today = datetime.now(ZoneInfo("Asia/Taipei")).date()
    for offset in range(calendar_days):
        day = today - timedelta(days=offset)
        if day.weekday() < 5:
            yield day.isoformat()


def marker_rows(day: str, captured: str, finished: str, report: dict):
    rows = []
    for market, details in report.items():
        rows.append({
            "run_id": str(uuid.uuid4()),
            "pipeline_name": "institutional_daily_snapshot",
            "source_name": "TWSE T86" if market == "TWSE" else "TPEx dailyTrade",
            "market": market,
            "data_date": day,
            "started_at": captured,
            "finished_at": finished,
            "status": "succeeded",
            "rows_read": details["source_rows"],
            "rows_inserted": details["validated_ordinary_rows"],
            "rows_updated": 0,
            "error_count": 0,
            "code_version": __import__("os").environ.get("GITHUB_SHA", "local"),
            "report": {
                "captured_at": captured,
                "source_endpoint": TWSE if market == "TWSE" else TPEX,
                "validated_ordinary_rows": details["validated_ordinary_rows"],
                "unique_symbols": details["symbols"],
                "validation": "passed",
                "backfill": True,
            },
        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-days", type=int, default=20)
    parser.add_argument("--calendar-days", type=int, default=45)
    args = parser.parse_args()
    if not 1 <= args.target_days <= 20:
        parser.error("--target-days must be between 1 and 20")
    if not args.target_days <= args.calendar_days <= 90:
        parser.error("--calendar-days must be between target-days and 90")

    store = SupabaseRestStore.from_env()
    successes = []
    failures = []
    for day in candidate_dates(args.calendar_days):
        if len(successes) >= args.target_days:
            break
        captured = datetime.now(timezone.utc).isoformat()
        try:
            rows, report = collect_both_markets(day, captured)
            # Persist the exact captured snapshot first; the succeeded markers are
            # written only after the full data write succeeds.
            write = store.insert_append_only("institutional_flows", rows, batch_size=400)
            finished = datetime.now(timezone.utc).isoformat()
            markers = marker_rows(day, captured, finished, report)
            marker_write = store.upsert("data_ingestion_runs", markers, batch_size=2)
            successes.append({
                "trade_date": day,
                "captured_at": captured,
                "rows": len(rows),
                "markets": report,
                "data_write": write,
                "marker_write": marker_write,
                "status": "succeeded",
            })
            print(json.dumps(successes[-1], ensure_ascii=False))
        except Exception as exc:
            failures.append({"trade_date": day, "error": str(exc)})
            print(json.dumps({"trade_date": day, "status": "skipped", "error": str(exc)}, ensure_ascii=False))
        time.sleep(0.35)

    summary = {
        "target_days": args.target_days,
        "completed_days": len(successes),
        "successes": successes,
        "skipped_dates": failures,
        "availability": "available_at remains NULL; publication time not independently verified",
        "eligibility": "only rows joined to succeeded per-market markers are visible to verified research views",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if len(successes) < args.target_days:
        raise SystemExit(f"Only {len(successes)} complete market dates captured; target was {args.target_days}")


if __name__ == "__main__":
    main()
