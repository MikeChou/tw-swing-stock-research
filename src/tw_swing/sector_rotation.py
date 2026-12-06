"""Two-snapshot industry rotation comparison; no forward-looking inference."""
from __future__ import annotations
import math
from datetime import date

def _snapshot_date(value,label):
 if not isinstance(value,str): raise ValueError(f"{label} as_of must be a canonical ISO date")
 try: parsed=date.fromisoformat(value)
 except ValueError as exc: raise ValueError(f"{label} as_of must be a real ISO date in canonical YYYY-MM-DD form") from exc
 if parsed.isoformat()!=value: raise ValueError(f"{label} as_of must be a canonical ISO date")
 return parsed

def compare_industry_snapshots(previous,current):
 """Compare two snapshots; match only same market, industry code and dictionary version."""
 prev_date,curr_date=previous.get("as_of"),current.get("as_of")
 if _snapshot_date(curr_date,"current")<=_snapshot_date(prev_date,"previous"):
  raise ValueError("current snapshot as_of must be later than previous snapshot")
 def index(snapshot):
  out={}
  for row in snapshot.get("industries",[]):
   key=(row.get("market"),row.get("industry_code"),row.get("industry_dictionary_version"))
   if key in out: raise ValueError(f"duplicate industry snapshot key: {key}")
   try: r20=float(row["median_relative_20"]); breadth=float(row["positive_breadth_20"]); count=int(row.get("member_count",0))
   except (KeyError,TypeError,ValueError,OverflowError): continue
   if not math.isfinite(r20) or not math.isfinite(breadth) or not 0<=breadth<=1 or count<1: continue
   out[key]=(r20,breadth,count)
  return out
 old,new=index(previous),index(current); results=[]
 for key in sorted(set(old).intersection(new)):
  old_r,old_b,old_n=old[key]; new_r,new_b,new_n=new[key]; dr,db=new_r-old_r,new_b-old_b
  if dr>0 and db>0: state="strengthening"
  elif dr<0 and db<0: state="weakening"
  elif dr>0 and db<0: state="narrow_leadership"
  elif dr<0 and db>0: state="broadening_but_lagging"
  else: state="mixed_or_flat"
  results.append({"market":key[0],"industry_code":key[1],"industry_dictionary_version":key[2],
   "previous_relative_20":old_r,"current_relative_20":new_r,"relative_20_change":dr,
   "previous_positive_breadth_20":old_b,"current_positive_breadth_20":new_b,"breadth_change":db,
   "previous_member_count":old_n,"current_member_count":new_n,"rotation_state":state})
 return {"previous_as_of":prev_date,"current_as_of":curr_date,"matched_industry_count":len(results),"industries":results}
