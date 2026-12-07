"""Capture official daily institutional flow snapshots into the private research database."""
from __future__ import annotations
import argparse, hashlib, json, uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from tw_swing.supabase_store import SupabaseRestStore

TWSE = "https://www.twse.com.tw/rwd/zh/fund/T86"
TPEX = "https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade"
TWSE_MASTER = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
TPEX_MASTER = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"

def fetch(url):
    req=Request(url,headers={"accept":"application/json","user-agent":"Mozilla/5.0 tw-swing-stock-research"})
    with urlopen(req,timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))

def master_codes(market):
    rows=fetch(TWSE_MASTER if market=="TWSE" else TPEX_MASTER)
    if not isinstance(rows,list): raise ValueError(f"{market} security master is malformed")
    codes=set()
    for row in rows:
        code=str(row.get("公司代號") or row.get("Code") or row.get("SecuritiesCompanyCode") or "").strip()
        if len(code)==4 and code.isdigit() and code[0] in "123456789": codes.add(code)
    if not codes: raise ValueError(f"{market} security master returned no ordinary shares")
    return codes

def payload_rows(payload):
    if isinstance(payload,dict) and isinstance(payload.get("fields"),list) and isinstance(payload.get("data"),list):
        return payload["fields"],payload["data"]
    tables = payload.get("tables",[]) if isinstance(payload,dict) else []
    if isinstance(tables,list):
        populated = [table for table in tables if isinstance(table,dict)
                     and isinstance(table.get("fields"),list)
                     and isinstance(table.get("data"),list) and table["data"]]
        if populated:
            return populated[0]["fields"],populated[0]["data"]
        valid_empty = [table for table in tables if isinstance(table,dict)
                       and isinstance(table.get("fields"),list)
                       and isinstance(table.get("data"),list)]
        if valid_empty:
            return valid_empty[0]["fields"],valid_empty[0]["data"]
    raise ValueError("institutional source fields/data missing")

def number(value):
    s=str(value if value is not None else "").strip().replace(",","")
    if not s or s in {"-","--","—"}: return None
    try: return int(float(s))
    except ValueError: return None

def collect(market, day, captured):
    codes=master_codes(market)
    if market=="TWSE":
        payload=fetch(TWSE+"?"+urlencode({"date":day.replace("-",""),"selectType":"ALL","response":"json"}))
        fields,rows=payload_rows(payload)
        names=["證券代號","證券名稱","外陸資買賣超股數(不含外資自營商)","投信買賣超股數","自營商買賣超股數","三大法人買賣超股數"]
        idx={name:fields.index(name) for name in names}
        endpoint=TWSE
        def values(row):
            return [str(row[idx[n]]).strip() for n in names]
    else:
        roc=f"{int(day[:4])-1911}/{day[5:7]}/{day[8:10]}"
        payload=fetch(TPEX+"?"+urlencode({"type":"Daily","sect":"EW","date":roc,"id":"","response":"json"}))
        fields,rows=payload_rows(payload)
        if len(fields)!=24: raise ValueError(f"TPEx field count changed: {len(fields)}")
        endpoint=TPEX
        def values(row):
            return [str(row[0]).strip(),str(row[1]).strip(),row[4],row[13],row[16],row[19],row[22],row[23]]
    result=[]
    for row in rows:
        if not isinstance(row,(list,tuple)): continue
        v=values(row)
        code=v[0]
        if code not in codes: continue
        if market=="TWSE":
            nums=[number(v[2]),number(v[3]),number(v[4]),number(v[5])]
            if any(x is None for x in nums): continue
            foreign,trust,dealer,total=nums
            if foreign+trust+dealer!=total: continue
            raw=dict(zip(names,v))
        else:
            nums=[number(x) for x in v[2:]]
            if any(x is None for x in nums): continue
            foreign,trust,d1,d2,dealer,total=nums
            if d1+d2!=dealer or foreign+trust+dealer!=total: continue
            dealer=d1+d2
            raw={"fields":fields,"values":list(row)}
        raw_json=json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        result.append({
            "market":market,"symbol":code,"trade_date":day,
            "foreign_net":foreign,"trust_net":trust,"dealer_net":dealer,"total_net":total,
            "available_at":None,"captured_at":captured,"source_endpoint":endpoint,
            "raw_payload":raw,"raw_payload_sha256":hashlib.sha256(raw_json.encode()).hexdigest(),
            "schema_version":"institutional-daily-v1"
        })
    if not result: raise RuntimeError(f"{market} returned zero validated ordinary-share rows for {day}")
    if len({r["symbol"] for r in result})!=len(result): raise RuntimeError(f"{market} duplicate symbols in {day}")
    return result, len(rows)

def collect_both_markets(day, captured):
    all_rows=[]; report={}
    for market in ("TWSE","TPEx"):
        rows,read=collect(market,day,captured)
        all_rows.extend(rows)
        report[market]={"source_rows":read,"validated_ordinary_rows":len(rows),"symbols":len({r["symbol"] for r in rows})}
    return all_rows, report

def candidate_dates():
    today=datetime.now(ZoneInfo("Asia/Taipei")).date()
    for offset in range(0,11):
        day=today.fromordinal(today.toordinal()-offset)
        if day.weekday()<5:
            yield day.isoformat()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--date",help="Trading date YYYY-MM-DD; if omitted, discover the latest date with both markets published")
    a=p.parse_args()
    if a.date:
        datetime.strptime(a.date,"%Y-%m-%d")
        candidates=[a.date]
    else:
        candidates=list(candidate_dates())
    captured=datetime.now(timezone.utc).isoformat()
    errors=[]
    for day in candidates:
        try:
            all_rows,report=collect_both_markets(day,captured)
            break
        except Exception as exc:
            errors.append({"date":day,"error":str(exc)})
    else:
        raise RuntimeError(json.dumps({"message":"no recent date had complete official TWSE and TPEx institutional data","attempts":errors},ensure_ascii=False))
    print(json.dumps({"phase":"validated_before_write","trade_date":day,"total_rows":len(all_rows),"markets":report},ensure_ascii=False))
    store=SupabaseRestStore.from_env()
    written=store.insert_append_only("institutional_flows",all_rows,batch_size=400)
    finished=datetime.now(timezone.utc).isoformat()
    run_records=[]
    for market, details in report.items():
        run_records.append({
            "run_id":str(uuid.uuid4()),"pipeline_name":"institutional_daily_snapshot","source_name":"TWSE T86" if market=="TWSE" else "TPEx dailyTrade","market":market,"data_date":day,
            "started_at":captured,"finished_at":finished,"status":"succeeded",
            "rows_read":details["source_rows"],"rows_inserted":details["validated_ordinary_rows"],
            "rows_updated":0,"error_count":0,"code_version":__import__("os").environ.get("GITHUB_SHA","local"),
            "report":{"captured_at":captured,"source_endpoint":TPEX if market=="TPEx" else TWSE,
                      "validated_ordinary_rows":details["validated_ordinary_rows"],
                      "unique_symbols":details["symbols"],"validation":"passed"}
        })
    run_write=store.upsert("data_ingestion_runs",run_records,batch_size=2)
    output={"status":"passed","trade_date":day,"captured_at":captured,"total_rows":len(all_rows),"write":written,"run_markers":run_write,"markets":report,"date_discovery_attempts":errors,"missing_values":"preserved as absent rows; never converted to zero","availability":"available_at left NULL until official publication timestamp is independently verified","snapshot_visibility":"only rows linked by report.captured_at to succeeded data_ingestion_runs are eligible for research reads"}
    print(json.dumps(output,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
