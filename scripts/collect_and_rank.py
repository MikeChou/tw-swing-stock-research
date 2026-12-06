import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tw_swing.collector import collect_latest
from tw_swing.rank_snapshot import build_snapshot_watchlist

out = ROOT / "artifacts"
out.mkdir(exist_ok=True)
payload = collect_latest()
(out / "latest_market_snapshot.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
ranking = build_snapshot_watchlist(payload)
(out / "first_snapshot_watchlist.json").write_text(json.dumps(ranking, ensure_ascii=False, indent=2), encoding="utf-8")
if ranking["items"]:
    with (out / "first_snapshot_watchlist.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(ranking["items"][0].keys()))
        writer.writeheader()
        writer.writerows(ranking["items"])
preview = [{key: item.get(key) for key in ("rank", "market", "symbol", "name", "close", "daily_change_pct", "turnover", "snapshot_score")}
           for item in ranking.get("items", [])]
print(json.dumps({"status": ranking["status"], "markets": ranking.get("markets"),
                  "ignored_count": ranking.get("ignored_count"),
                  "candidate_count": ranking.get("candidate_count"),
                  "top_candidates": preview,
                  "errors": payload.get("errors")}, ensure_ascii=False, indent=2))
if not payload.get("markets"):
    raise SystemExit("Both official market sources failed; see artifacts/latest_market_snapshot.json")
