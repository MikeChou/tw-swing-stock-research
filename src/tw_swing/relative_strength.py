"""Relative-strength calculations on validated adjusted trading-session closes."""
from __future__ import annotations
import math
from datetime import date
MIN_OBSERVATIONS=61
def _validated_series(rows,label,allowed_adjustments=("adjusted",)):
 if len(rows)<MIN_OBSERVATIONS: raise ValueError(f"{label} requires at least {MIN_OBSERVATIONS} observations")
 by_date={}
 for row in rows:
  day,close=row.get("trade_date"),row.get("adjusted_close")
  if row.get("price_adjustment") not in allowed_adjustments: raise ValueError(f"{label} contains non-adjusted or unsupported price state")
  try: value=float(close)
  except (TypeError,ValueError) as exc: raise ValueError(f"{label} contains invalid adjusted_close") from exc
  if not isinstance(day,str) or not math.isfinite(value) or value<=0: raise ValueError(f"{label} contains invalid date or adjusted_close")
  try: parsed=date.fromisoformat(day)
  except ValueError as exc: raise ValueError(f"{label} contains invalid trade_date: {day}") from exc
  if parsed.isoformat()!=day: raise ValueError(f"{label} contains non-canonical trade_date: {day}")
  if day in by_date: raise ValueError(f"{label} contains duplicate trade_date: {day}")
  by_date[day]=value
 return dict(sorted(by_date.items()))
def _period_return(series,sessions):
 dates=list(series)
 if len(dates)<sessions+1: raise ValueError(f"not enough observations for {sessions}-session return")
 return series[dates[-1]]/series[dates[-(sessions+1)]]-1.0
def calculate_relative_strength(stock_rows,benchmark_rows,peer_rows=None):
 """Calculate 20/60-session returns; peers must share every common session and as-of date."""
 stock=_validated_series(stock_rows,"stock"); benchmark=_validated_series(benchmark_rows,"benchmark",("adjusted","total_return_index"))
 common=sorted(set(stock).intersection(benchmark))
 if len(common)<MIN_OBSERVATIONS: raise ValueError(f"stock/benchmark overlap requires {MIN_OBSERVATIONS} sessions")
 s={d:stock[d] for d in common}; b={d:benchmark[d] for d in common}
 result={"as_of":common[-1],"observations":len(common),"return_20":_period_return(s,20),"return_60":_period_return(s,60),
         "benchmark_return_20":_period_return(b,20),"benchmark_return_60":_period_return(b,60)}
 result["relative_20"]=result["return_20"]-result["benchmark_return_20"]
 result["relative_60"]=result["return_60"]-result["benchmark_return_60"]
 if peer_rows is not None:
  metrics={}
  for symbol,rows in peer_rows.items():
   try:
    peer=_validated_series(rows,f"peer {symbol}")
    if sorted(set(peer).intersection(common))!=common: continue
    aligned={d:peer[d] for d in common}
    metrics[str(symbol)]={f"return_{h}":_period_return(aligned,h) for h in (20,60)}
   except (ValueError,TypeError): continue
  for h in (20,60):
   key=f"return_{h}"; values=sorted(item[key] for item in metrics.values())
   result[f"peer_count_{h}"]=len(values)
   result[f"peer_percentile_{h}"]=(100.0*(sum(v<result[key] for v in values)+.5*sum(v==result[key] for v in values))/len(values) if values else None)
 return result
