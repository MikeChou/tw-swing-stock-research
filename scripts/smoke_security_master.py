"""Live smoke test for official TWSE and TPEx security master APIs."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from tw_swing.security_master import fetch_twse_security_master, fetch_tpex_security_master

def validate(market: str, rows: list[dict], expected_symbol: str, expected_industry: str) -> dict:
    if len(rows) < 100:
        raise RuntimeError(f"{market}: implausibly small security master ({len(rows)} rows)")
    symbols = {row["symbol"] for row in rows}
    if expected_symbol not in symbols:
        raise RuntimeError(f"{market}: expected sample {expected_symbol} not found")
    sample = next(row for row in rows if row["symbol"] == expected_symbol)
    if sample["industry_name"] != expected_industry:
        raise RuntimeError(f"{market}: sample industry mismatch: {sample['industry_name']}")
    missing = sum(not row["industry_code"] for row in rows)
    if missing / len(rows) > 0.05:
        raise RuntimeError(f"{market}: industry-code coverage too low ({len(rows)-missing}/{len(rows)})")
    return {"market": market, "row_count": len(rows), "industry_code_count": len(rows)-missing,
            "industry_code_coverage": round((len(rows)-missing)/len(rows), 4),
            "expected_sample_found": expected_symbol, "sample_industry": sample["industry_name"],
            "source_report_dates": sorted({r["source_report_date"] for r in rows if r["source_report_date"]})}

def main() -> None:
    result = [validate("TWSE", fetch_twse_security_master(), "2330", "半導體業"),
              validate("TPEx", fetch_tpex_security_master(), "3105", "半導體業")]
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    masters = {
        "collected_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "markets": {
            "TWSE": fetch_twse_security_master(),
            "TPEx": fetch_tpex_security_master(),
        },
        "point_in_time_industry_history": False,
        "instrument_type_classification_complete": False,
    }
    (artifacts / "security_master_snapshot.json").write_text(
        json.dumps(masters, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    csv_path = artifacts / "security_master_snapshot.csv"
    fields = [
        "market", "symbol", "name", "company_name", "industry_code", "industry_name",
        "industry_dictionary_version", "instrument_type", "listing_status", "listing_date",
        "source_report_date", "source_endpoint", "fetched_at",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for market in ("TWSE", "TPEx"):
            writer.writerows(masters["markets"][market])
    print(json.dumps({
        "status": "passed", "markets": result,
        "instrument_type_classification_complete": False,
        "point_in_time_industry_history": False,
        "outputs": [
            "artifacts/security_master_snapshot.json",
            "artifacts/security_master_snapshot.csv",
        ],
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()