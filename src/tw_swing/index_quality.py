"""Readiness audit for paired TWSE/TPEx total-return benchmark series."""
from __future__ import annotations
from datetime import date
import math
MIN_BENCHMARK_SESSIONS=61
def _valid(rows,market,index_code):
    out={}; errors=[]
    for row in rows:
        if row.get("market")!=market or row.get("index_code")!=index_code: errors.append("market_or_index_mismatch"); continue
        if row.get("index_type")!="total_return" or row.get("price_adjustment")!="total_return_index": errors.append("not_total_return_index"); continue
        day=row.get("trade_date"); close=row.get("adjusted_close",row.get("close"))
        try: parsed=date.fromisoformat(day); value=float(close)
        except (TypeError,ValueError): errors.append("invalid_date_or_close"); continue
        if parsed.isoformat()!=day or not math.isfinite(value) or value<=0: errors.append("invalid_date_or_close"); continue
        if day in out: errors.append("duplicate_trade_date"); continue
        out[day]=value
    return out,errors
def audit_benchmark_readiness(twse_rows,tpex_rows,min_sessions=MIN_BENCHMARK_SESSIONS):
    if isinstance(min_sessions,bool) or not isinstance(min_sessions,int) or min_sessions<2: raise ValueError("min_sessions must be an integer >= 2")
    twse,te=_valid(twse_rows,"TWSE","TAIEX"); tpex,pe=_valid(tpex_rows,"TPEx","OTC_INDEX")
    common=sorted(set(twse).intersection(tpex))
    return {"twse_sessions":len(twse),"tpex_sessions":len(tpex),"common_sessions":len(common),
      "first_common_date":common[0] if common else None,"last_common_date":common[-1] if common else None,
      "required_sessions":min_sessions,"ready":len(common)>=min_sessions and not te and not pe,
      "errors":{"TWSE":sorted(set(te)),"TPEx":sorted(set(pe))},
      "blockers":([] if len(common)>=min_sessions else ["insufficient_common_total_return_sessions"])+(["invalid_TWSE_rows"] if te else [])+(["invalid_TPEx_rows"] if pe else [])}
