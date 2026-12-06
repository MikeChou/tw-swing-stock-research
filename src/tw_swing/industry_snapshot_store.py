"""Immutable SQLite history for computed industry-strength snapshots."""
from __future__ import annotations
import hashlib, json, math, sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS industry_snapshot_batches (
 batch_id TEXT PRIMARY KEY, as_of TEXT NOT NULL, payload_sha256 TEXT NOT NULL, captured_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_industry_snapshot_batches_asof ON industry_snapshot_batches(as_of,captured_at);
CREATE TABLE IF NOT EXISTS industry_strength_snapshots (
 batch_id TEXT NOT NULL REFERENCES industry_snapshot_batches(batch_id),
 market TEXT NOT NULL CHECK(market IN ('TWSE','TPEx')), industry_code TEXT NOT NULL,
 industry_dictionary_version TEXT NOT NULL, member_count INTEGER NOT NULL CHECK(member_count>0),
 median_relative_20 REAL NOT NULL, median_relative_60 REAL NOT NULL,
 positive_breadth_20 REAL NOT NULL CHECK(positive_breadth_20 BETWEEN 0 AND 1),
 positive_breadth_60 REAL NOT NULL CHECK(positive_breadth_60 BETWEEN 0 AND 1),
 leaders_json TEXT NOT NULL,
 PRIMARY KEY(batch_id,market,industry_code,industry_dictionary_version),
 FOREIGN KEY(batch_id) REFERENCES industry_snapshot_batches(batch_id)
);
CREATE INDEX IF NOT EXISTS idx_industry_strength_lookup ON industry_strength_snapshots(market,industry_code,industry_dictionary_version);
"""

def _date(value):
    if not isinstance(value,str): raise ValueError("as_of must be a canonical ISO YYYY-MM-DD date")
    try: parsed=date.fromisoformat(value)
    except ValueError as exc: raise ValueError("as_of must be a real ISO YYYY-MM-DD date") from exc
    if parsed.isoformat()!=value: raise ValueError("as_of must be a canonical ISO YYYY-MM-DD date")
    return value

def _prepare(rows: Iterable[dict]):
    output=[]; seen=set()
    for row in rows:
        if not isinstance(row,dict): raise ValueError("industry snapshot rows must be objects")
        market=row.get("market"); code=str(row.get("industry_code") or "").strip()
        version=str(row.get("industry_dictionary_version") or "").strip()
        if market not in {"TWSE","TPEx"}: raise ValueError(f"unsupported market: {market}")
        if not code or not version: raise ValueError("industry_code and industry_dictionary_version are required")
        key=(market,code,version)
        if key in seen: raise ValueError(f"duplicate industry snapshot key: {key}")
        seen.add(key)
        try:
            count=int(row["member_count"])
            metrics={k:float(row[k]) for k in ("median_relative_20","median_relative_60","positive_breadth_20","positive_breadth_60")}
        except (KeyError,TypeError,ValueError,OverflowError) as exc: raise ValueError(f"invalid industry snapshot metrics for {key}") from exc
        if isinstance(row.get("member_count"),bool) or count<1: raise ValueError(f"member_count must be positive for {key}")
        if not all(math.isfinite(v) for v in metrics.values()): raise ValueError(f"industry metrics must be finite for {key}")
        if any(not 0<=metrics[k]<=1 for k in ("positive_breadth_20","positive_breadth_60")):
            raise ValueError(f"breadth must be between 0 and 1 for {key}")
        leaders=row.get("leaders",[])
        if not isinstance(leaders,list) or any(not isinstance(x,str) or not x.strip() for x in leaders):
            raise ValueError(f"leaders must be a list of non-empty symbols for {key}")
        output.append({"market":market,"industry_code":code,"industry_dictionary_version":version,
                       "member_count":count,**metrics,"leaders":[x.strip() for x in leaders]})
    return sorted(output,key=lambda x:(x["market"],x["industry_code"],x["industry_dictionary_version"]))

class IndustrySnapshotStore:
    """Append-only SQLite store; same-date revisions remain separately queryable."""
    def __init__(self,database_path):
        self.database_path=str(database_path); Path(self.database_path).parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as db: db.executescript(SCHEMA)
    def _connect(self):
        db=sqlite3.connect(self.database_path); db.row_factory=sqlite3.Row; db.execute("PRAGMA foreign_keys=ON"); return db
    def save_snapshot(self,as_of,rows,captured_at=None):
        as_of=_date(as_of); rows=_prepare(rows)
        if not rows: raise ValueError("refusing to save an empty industry snapshot")
        payload=json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
        digest=hashlib.sha256(payload.encode()).hexdigest()
        batch_id=hashlib.sha256(f"{as_of}:{digest}".encode()).hexdigest()
        stamp=captured_at or datetime.now(timezone.utc).isoformat()
        try: parsed=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        except (TypeError,ValueError) as exc: raise ValueError("captured_at must be an ISO datetime") from exc
        if parsed.tzinfo is None: raise ValueError("captured_at must include a timezone")
        inserted=0
        with self._connect() as db:
            inserted=db.execute("INSERT OR IGNORE INTO industry_snapshot_batches VALUES(?,?,?,?)",(batch_id,as_of,digest,stamp)).rowcount
            if inserted:
                for r in rows:
                    db.execute("""INSERT INTO industry_strength_snapshots VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (batch_id,r["market"],r["industry_code"],r["industry_dictionary_version"],r["member_count"],
                         r["median_relative_20"],r["median_relative_60"],r["positive_breadth_20"],r["positive_breadth_60"],
                         json.dumps(r["leaders"],ensure_ascii=False)))
        return {"batch_id":batch_id,"as_of":as_of,"industry_count":len(rows),"inserted_batch":bool(inserted),
                "inserted_rows":len(rows) if inserted else 0,"duplicate_batch":not bool(inserted)}
    def get_snapshot(self,as_of,market=None,batch_id=None):
        as_of=_date(as_of)
        if market is not None and market not in {"TWSE","TPEx"}: raise ValueError(f"unsupported market: {market}")
        with self._connect() as db:
            if batch_id is None:
                batch=db.execute("SELECT * FROM industry_snapshot_batches WHERE as_of=? ORDER BY captured_at DESC,batch_id DESC LIMIT 1",(as_of,)).fetchone()
            else: batch=db.execute("SELECT * FROM industry_snapshot_batches WHERE as_of=? AND batch_id=?",(as_of,batch_id)).fetchone()
            if batch is None: return {"as_of":as_of,"industries":[],"batch_id":None}
            sql="SELECT * FROM industry_strength_snapshots WHERE batch_id=?"; params=[batch["batch_id"]]
            if market is not None: sql+=" AND market=?"; params.append(market)
            sql+=" ORDER BY market,industry_code,industry_dictionary_version"
            rows=db.execute(sql,params).fetchall()
        items=[]
        for item in rows:
            r=dict(item); r["leaders"]=json.loads(r.pop("leaders_json")); r.pop("batch_id",None); items.append(r)
        return {"as_of":batch["as_of"],"captured_at":batch["captured_at"],"batch_id":batch["batch_id"],"industries":items}
    def list_snapshots(self,market=None):
        if market is not None and market not in {"TWSE","TPEx"}: raise ValueError(f"unsupported market: {market}")
        sql="""SELECT b.batch_id,b.as_of,b.captured_at,COUNT(s.industry_code) AS industry_count
               FROM industry_snapshot_batches b JOIN industry_strength_snapshots s ON s.batch_id=b.batch_id"""
        params=[]
        if market is not None: sql+=" WHERE s.market=?"; params.append(market)
        sql+=" GROUP BY b.batch_id,b.as_of,b.captured_at ORDER BY b.as_of,b.captured_at"
        with self._connect() as db: return [dict(r) for r in db.execute(sql,params).fetchall()]
