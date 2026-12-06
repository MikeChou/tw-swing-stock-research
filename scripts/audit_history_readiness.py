"""Report which candidate securities have sufficient adjusted daily history."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tw_swing.historical_store import HistoricalPriceStore
from tw_swing.history_readiness import audit_history_readiness

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--universe", required=True, type=Path, help="CSV columns: market,symbol")
parser.add_argument("--db", type=Path, default=Path("data/historical_prices.sqlite"))
parser.add_argument("--minimum-observations", type=int, default=61)
parser.add_argument("--output", type=Path, default=Path("artifacts/history_readiness.json"))
args = parser.parse_args()

with args.universe.open("r", encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    if not reader.fieldnames or not {"market", "symbol"}.issubset(reader.fieldnames):
        raise SystemExit("Universe CSV must include market,symbol")
    securities = [{"market": row["market"].strip(), "symbol": row["symbol"].strip()}
                  for row in reader if row.get("market") and row.get("symbol")]

store = HistoricalPriceStore(args.db)
report = audit_history_readiness(store, securities, args.minimum_observations)
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({key: report[key] for key in
                  ("minimum_observations", "security_count", "ready_count", "blocked_count", "warning")},
                 ensure_ascii=False, indent=2))
