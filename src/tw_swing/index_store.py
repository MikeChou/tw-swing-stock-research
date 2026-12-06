"""Append-only SQLite history for official benchmark index levels."""
from __future__ import annotations
import hashlib,json,math,sqlite3
from datetime import date,datetime,timezone
from pathlib import Path
from typing import Iterable
SCHEMA="""
CREATE TABLE IF NOT EXISTS index_history_records (
 record_id TEXT PRIMARY KEY, market TEXT NOT NULL CHECK(market IN ('TWSE','TPEx')),
 index_code TEXT NOT NULL, index_type TEXT NOT NULL CHECK(index_type IN ('price','total_return')),
 trade_date TEXT NOT NULL, close REAL NOT NULL CHECK(close>0),
 price_adjustment TEXT NOT NULL CHECK(price_adjustment IN ('index_level','total_return_index')),
 source_endpoint TEXT NOT NULL, source_payload_sha256 TEXT NOT NULL,
 raw_source_record_json TEXT NOT NULL, captured_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_index_history_lookup ON index_history_records(market,index_code,index_type,trade_date,captured_at);
"""
def _validate(r):
 required=("market","index_code","index_type","trade_date","close","price_adjustment","source_endpoint","source_payload_sha256","raw_source_record")
 if any(r.get(k) in (None,"") for k in required): raise ValueError("index row missing required fields")
 if r["market"] not in {"TWSE","TPEx"}: raise ValueError("unsupported market")
 if r["index_type"] not in {"price","total_return"}: raise ValueError("unsupported index_type")
 if r["price_adjustment"] not in {"index_level","total_return_index"}: raise ValueError("unsupported index adjustment state")
 try: d=date.fromisoformat(r["trade_date"])
 except (TypeError,ValueError) as exc: raise ValueError("trade_date must be a real ISO date") from exc
 if d.isoformat()!=r["trade_date"]: raise ValueError("trade_date must be canonical ISO date")
 if isinstance(r["close"],bool) or not isinstance(r["close"],(int,float)) or not math.isfinite(r["close"]) or r["close"]<=0: raise ValueError("index close must be finite and positive")
 if not isinstance(r["raw_source_record"],(dict,list)): raise ValueError("raw source record must be preserved")
class IndexHistoryStore:
 """Store source versions immutably; series reads select the latest capture per date."""
 def __init__(self,path):
  self.path=str(path); Path(self.path).parent.mkdir(parents=True,exist_ok=True)
  with self._db() as db: db.executescript(SCHEMA)
 def _db(self):
  db=sqlite3.connect(self.path); db.row_factory=sqlite3.Row; return db
 def insert_rows(self,rows:Iterable[dict],captured_at=None):
  stamp=captured_at or datetime.now(timezone.utc).isoformat()
  try: parsed=datetime.fromisoformat(stamp.replace("Z","+00:00"))
  except (TypeError,ValueError) as exc: raise ValueError("captured_at must be an ISO datetime") from exc
  if parsed.tzinfo is None: raise ValueError("captured_at must include a timezone")
  prepared=[]; seen=set()
  for r in rows:
   _validate(r); raw=json.dumps(r["raw_source_record"],ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
   ident={"market":r["market"],"index_code":r["index_code"],"index_type":r["index_type"],"trade_date":r["trade_date"],"source_payload_sha256":r["source_payload_sha256"],"raw_sha256":hashlib.sha256(raw.encode()).hexdigest()}
   rid=hashlib.sha256(json.dumps(ident,sort_keys=True,separators=(",",":")).encode()).hexdigest()
   if rid in seen: raise ValueError("duplicate index row in input batch")
   seen.add(rid); prepared.append((rid,r,raw))
  inserted=duplicates=0
  with self._db() as db:
   for rid,r,raw in prepared:
    cur=db.execute("INSERT OR IGNORE INTO index_history_records VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(rid,r["market"],r["index_code"],r["index_type"],r["trade_date"],r["close"],r["price_adjustment"],r["source_endpoint"],r["source_payload_sha256"],raw,stamp))
    if cur.rowcount: inserted+=1
    else: duplicates+=1
  return {"processed":len(prepared),"inserted":inserted,"duplicates":duplicates}
 def get_series(self,market,index_code,index_type,start_date=None,end_date=None):
  if market not in {"TWSE","TPEx"}: raise ValueError("unsupported market")
  if index_type not in {"price","total_return"}: raise ValueError("unsupported index_type")
  clauses=["market=?","index_code=?","index_type=?"]; params=[market,index_code,index_type]
  for field,value,op in (("trade_date",start_date,">="),("trade_date",end_date,"<=")):
   if value is not None: clauses.append(field+op+"?"); params.append(value)
  with self._db() as db: rows=db.execute("SELECT * FROM index_history_records WHERE "+" AND ".join(clauses)+" ORDER BY trade_date,captured_at,record_id",params).fetchall()
  latest={}
  for r in rows: latest[r["trade_date"]]=dict(r)
  return [{"trade_date":r["trade_date"],"adjusted_close":r["close"],"price_adjustment":r["price_adjustment"],"source_endpoint":r["source_endpoint"]} for _,r in sorted(latest.items())]
 def coverage(self):
  sql="SELECT market,index_code,index_type,COUNT(DISTINCT trade_date) AS session_count,MIN(trade_date) AS first_trade_date,MAX(trade_date) AS last_trade_date FROM index_history_records GROUP BY market,index_code,index_type ORDER BY market,index_code,index_type"
  with self._db() as db: return [dict(r) for r in db.execute(sql).fetchall()]
