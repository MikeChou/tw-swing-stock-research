"""Relative-strength calculations on validated adjusted trading-session closes.

No prices are downloaded and no market/industry membership is inferred.
Callers must provide adjusted observations and validated benchmarks/peers.
"""
from __future__ import annotations
import math
from datetime import date

MIN_OBSERVATIONS = 61

def _validated_series(rows, label):
    if len(rows) < MIN_OBSERVATIONS:
        raise ValueError(f"{label} requires at least {MIN_OBSERVATIONS} observations")
    by_date = {}
    for row in rows:
        day, close = row.get("trade_date"), row.get("adjusted_close")
        if row.get("price_adjustment") != "adjusted":
            raise ValueError(f"{label} contains non-adjusted price rows")
        try:
            value = float(close)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{label} contains invalid adjusted_close") from exc
        if not isinstance(day, str) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{label} contains invalid date or adjusted_close")
        try:
            parsed_day = date.fromisoformat(day)
        except ValueError as exc:
            raise ValueError(f"{label} contains invalid trade_date: {day}") from exc
        if parsed_day.isoformat() != day:
            raise ValueError(f"{label} contains non-canonical trade_date: {day}")
        if day in by_date:
            raise ValueError(f"{label} contains duplicate trade_date: {day}")
        by_date[day] = value
    return dict(sorted(by_date.items()))

def _period_return(series, sessions):
    dates = list(series)
    if len(dates) < sessions + 1:
        raise ValueError(f"not enough observations for {sessions}-session return")
    return series[dates[-1]] / series[dates[-(sessions + 1)]] - 1.0

def calculate_relative_strength(stock_rows, benchmark_rows, peer_rows=None):
    """Calculate absolute and benchmark-relative 20/60-session returns.

    peer_rows maps symbol to adjusted rows from the same market and industry
    classification version. Missing/invalid peers are omitted, not zero-filled.
    """
    stock, benchmark = _validated_series(stock_rows, "stock"), _validated_series(benchmark_rows, "benchmark")
    common = sorted(set(stock).intersection(benchmark))
    if len(common) < MIN_OBSERVATIONS:
        raise ValueError(f"stock/benchmark overlap requires {MIN_OBSERVATIONS} sessions")
    s = {day: stock[day] for day in common}
    b = {day: benchmark[day] for day in common}
    result = {"as_of": common[-1], "observations": len(common),
              "return_20": _period_return(s, 20), "return_60": _period_return(s, 60),
              "benchmark_return_20": _period_return(b, 20),
              "benchmark_return_60": _period_return(b, 60)}
    result["relative_20"] = result["return_20"] - result["benchmark_return_20"]
    result["relative_60"] = result["return_60"] - result["benchmark_return_60"]
    if peer_rows is not None:
        metrics = {}
        for symbol, rows in peer_rows.items():
            try:
                peer = _validated_series(rows, f"peer {symbol}")
                overlap = sorted(set(peer).intersection(common))
                if len(overlap) < MIN_OBSERVATIONS:
                    continue
                aligned = {day: peer[day] for day in overlap}
                metrics[str(symbol)] = {f"return_{h}": _period_return(aligned, h) for h in (20, 60)}
            except (ValueError, TypeError):
                continue
        for horizon in (20, 60):
            key = f"return_{horizon}"
            values = sorted(item[key] for item in metrics.values())
            result[f"peer_count_{horizon}"] = len(values)
            result[f"peer_percentile_{horizon}"] = (
                100.0 * (sum(v < result[key] for v in values) + 0.5 * sum(v == result[key] for v in values)) / len(values)
                if values else None)
    return result