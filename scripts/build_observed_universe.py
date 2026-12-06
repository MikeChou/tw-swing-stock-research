"""Create a date-stamped candidate CSV from artifacts/latest_market_snapshot.json."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tw_swing.universe import build_observed_universe

source = ROOT / "artifacts" / "latest_market_snapshot.json"
if not source.exists():
    raise SystemExit("Missing artifacts/latest_market_snapshot.json; run scripts/collect_and_rank.py first")
snapshot = json.loads(source.read_text(encoding="utf-8"))
universe = build_observed_universe(snapshot)
out = ROOT / "artifacts"
(out / "observed_universe.json").write_text(
    json.dumps(universe, ensure_ascii=False, indent=2), encoding="utf-8"
)
csv_path = out / "observed_universe.csv"
fields = ["market", "symbol", "name", "snapshot_trade_date",
          "membership_status", "industry", "industry_status", "source"]
with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    writer.writerows(universe["securities"])
print(json.dumps({
    "universe_type": universe["universe_type"],
    "complete_security_master": universe["complete_security_master"],
    "industry_classification_complete": universe["industry_classification_complete"],
    "summary": universe["summary"],
    "security_count": len(universe["securities"]),
    "exclusion_count": len(universe["exclusions"]),
    "outputs": ["artifacts/observed_universe.json", "artifacts/observed_universe.csv"],
}, ensure_ascii=False, indent=2))
