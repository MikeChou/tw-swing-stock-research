"""Real-data one-day smoke test for official benchmark parsers and SQLite storage."""
import json
from pathlib import Path
from tw_swing.index_history import fetch_benchmark_index_day
from tw_swing.index_store import IndexHistoryStore

def main():
    result=fetch_benchmark_index_day("2026-12-04")
    for market in ("TWSE","TPEx"):
        rows=result["markets"].get(market,[])
        if len(rows)!=2 or {r["index_type"] for r in rows}!={"price","total_return"}:
            raise SystemExit(f"{market} index smoke failed: {result['errors'].get(market,'missing price/total-return rows')}")
    Path("artifacts").mkdir(exist_ok=True)
    store=IndexHistoryStore("artifacts/index_history.sqlite")
    result["storage"]=store.insert_rows(result["markets"]["TWSE"]+result["markets"]["TPEx"])
    result["coverage"]=store.coverage()
    Path("artifacts/index_history_smoke.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
