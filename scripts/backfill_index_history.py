"""Run a deliberately small official benchmark history backfill."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from tw_swing.index_backfill import backfill_indices,iter_weekdays
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--start-date",required=True); p.add_argument("--end-date",required=True)
 p.add_argument("--db",default="artifacts/index_history.sqlite"); p.add_argument("--checkpoint",default="artifacts/index_checkpoint.json")
 p.add_argument("--retries",type=int,default=2); p.add_argument("--delay-seconds",type=float,default=1.0); p.add_argument("--dry-run",action="store_true"); a=p.parse_args()
 days=iter_weekdays(a.start_date,a.end_date)
 if a.dry_run: print(json.dumps({"dry_run":True,"weekdays":days,"market_requests":len(days)*2},ensure_ascii=False,indent=2)); return 0
 result=backfill_indices(a.start_date,a.end_date,a.db,a.checkpoint,a.retries,a.delay_seconds)
 Path("artifacts").mkdir(exist_ok=True); Path("artifacts/index_backfill_result.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
 print(json.dumps({"counts":result["counts"],"coverage":result["coverage"],"errors":result["errors"]},ensure_ascii=False,indent=2))
 return 1 if result["counts"]["failed"] else 0
if __name__=="__main__": raise SystemExit(main())
