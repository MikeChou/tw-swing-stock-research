"""Real-data one-day smoke test for both official benchmark indexes."""
import json
from pathlib import Path
from tw_swing.index_history import fetch_benchmark_index_day
def main():
    result=fetch_benchmark_index_day("2026-12-04")
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/index_history_smoke.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))
    for market in ("TWSE","TPEx"):
        rows=result["markets"].get(market,[])
        if len(rows)!=2 or {r["index_type"] for r in rows}!={"price","total_return"}:
            raise SystemExit(f"{market} index smoke failed: {result['errors'].get(market,'missing price/total-return rows')}")
if __name__ == "__main__": main()
