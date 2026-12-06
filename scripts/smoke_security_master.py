"""Live smoke test and artifact export for official TWSE/TPEx security masters."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from tw_swing.security_master import fetch_twse_security_master, fetch_tpex_security_master
from tw_swing.collector import collect_latest
from tw_swing.universe import build_verified_universe


def validate(market: str, rows: list[dict], expected_symbol: str, expected_industry: str) -> dict:
    if len(rows) < 100:
        raise RuntimeError(f"{market}: implausibly small security master ({len(rows)} rows)")
    symbols = {row["symbol"] for row in rows}
    if expected_symbol not in symbols:
        raise RuntimeError(f"{market}: expected sample {expected_symbol} not found")
    sample = next(row for row in rows if row["symbol"] == expected_symbol)
    if sample["industry_name"] != expected_industry:
        raise RuntimeError(f"{market}: sample industry mismatch: {sample['industry_name']}")
    industry_applicable = [row for row in rows if row["instrument_type"] != "TDR"]
    code_count = sum(bool(row["industry_code"]) for row in industry_applicable)
    mapped_count = sum(bool(row["industry_name"]) for row in industry_applicable)
    return {
        "market": market,
        "row_count": len(rows),
        "industry_applicable_count": len(industry_applicable),
        "industry_code_count": code_count,
        "industry_code_coverage": round(code_count / len(industry_applicable), 4),
        "industry_name_mapped_count": mapped_count,
        "industry_name_mapping_ratio": round(mapped_count / len(industry_applicable), 4),
        "unknown_industry_codes": sorted({
            row["industry_code"] for row in rows
            if row["industry_code"] and not row["industry_name"]
        }),
        "instrument_type_counts": {
            kind: sum(row["instrument_type"] == kind for row in rows)
            for kind in sorted({row["instrument_type"] for row in rows})
        },
        "unclassified_instrument_count": sum(
            row["instrument_type"] == "unclassified" for row in rows
        ),
        "instrument_type_classification_complete": all(
            row["instrument_type"] != "unclassified" for row in rows
        ),
        "expected_sample_found": expected_symbol,
        "sample_industry": sample["industry_name"],
        "source_report_dates": sorted({
            row["source_report_date"] for row in rows if row["source_report_date"]
        }),
        "point_in_time_industry_history": False,
    }


def main() -> None:
    masters = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "markets": {
            "TWSE": fetch_twse_security_master(),
            "TPEx": fetch_tpex_security_master(),
        },
        "point_in_time_industry_history": False,
    }
    result = [
        validate("TWSE", masters["markets"]["TWSE"], "2330", "半導體業"),
        validate("TPEx", masters["markets"]["TPEx"], "3105", "半導體業"),
    ]
    masters["validation_summary"] = result
    masters["instrument_type_classification_complete"] = all(
        row["instrument_type"] != "unclassified"
        for market_rows in masters["markets"].values() for row in market_rows
    )
    quote_snapshot = collect_latest()
    if quote_snapshot.get("errors") or not all(
        market in quote_snapshot.get("markets", {}) for market in ("TWSE", "TPEX")
    ):
        raise RuntimeError(f"daily quote snapshot incomplete: {quote_snapshot.get('errors')}")
    master_blocks = {
        "markets": {
            market: {"rows": rows}
            for market, rows in masters["markets"].items()
        }
    }
    verified = build_verified_universe(quote_snapshot, master_blocks)
    masters["verified_universe_summary"] = {
        "universe_type": verified["universe_type"],
        "security_count": len(verified["securities"]),
        "summary": verified["summary"],
        "exclusion_count": len(verified["exclusions"]),
    }
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    (artifacts / "security_master_snapshot.json").write_text(
        json.dumps(masters, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fields = [
        "market", "symbol", "name", "company_name", "industry_code", "industry_name",
        "industry_dictionary_version", "source_industry_code", "instrument_type",
        "instrument_type_status", "listing_status", "listing_date",
        "source_report_date", "unified_business_no", "effective_from", "effective_to",
        "source_endpoint", "fetched_at",
    ]
    with (artifacts / "security_master_snapshot.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for market in ("TWSE", "TPEx"):
            writer.writerows(masters["markets"][market])
    verified_fields = [
        "market", "symbol", "name", "industry_code", "industry_name",
        "industry_dictionary_version", "instrument_type", "membership_status",
        "snapshot_trade_date", "open", "high", "low", "close", "volume", "turnover", "source",
    ]
    with (artifacts / "verified_ordinary_share_universe.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=verified_fields)
        writer.writeheader()
        writer.writerows(verified["securities"])
    (artifacts / "verified_ordinary_share_universe.json").write_text(
        json.dumps(verified, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "status": "passed",
        "markets": result,
        "verified_universe": masters["verified_universe_summary"],
        "instrument_type_classification_complete": all(
            row["instrument_type"] != "unclassified"
            for market_rows in masters["markets"].values() for row in market_rows
        ),
        "point_in_time_industry_history": False,
        "outputs": [
            "artifacts/security_master_snapshot.json",
            "artifacts/security_master_snapshot.csv",
            "artifacts/verified_ordinary_share_universe.json",
            "artifacts/verified_ordinary_share_universe.csv",
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
