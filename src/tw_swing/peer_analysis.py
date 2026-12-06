"""Industry peer benchmarking for cross-listed TWSE/TPEx common shares.

Inputs must be normalized from official exchange classifications and adjusted daily
prices. The module deliberately rejects incomplete peer samples instead of imputing.
"""
from __future__ import annotations
from statistics import median
from typing import Any


def _return(prices: list[float], period: int) -> float | None:
    if len(prices) <= period:
        return None
    base, last = prices[-period-1], prices[-1]
    if base <= 0 or last <= 0:
        return None
    return last / base - 1


def _daily_returns(prices: list[float], period: int = 60) -> list[float]:
    values = prices[-(period + 1):]
    if len(values) < period + 1 or any(p <= 0 for p in values):
        return []
    return [values[i] / values[i - 1] - 1 for i in range(1, len(values))]


def _correlation(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 20:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    dx, dy = [x - mx for x in xs], [y - my for y in ys]
    vx, vy = sum(x*x for x in dx), sum(y*y for y in dy)
    if vx == 0 or vy == 0:
        return None
    return sum(x*y for x, y in zip(dx, dy)) / (vx * vy) ** 0.5


def compare_industry_peers(universe: list[dict[str, Any]], symbol: str,
                           market: str | None = None, min_peers: int = 4) -> dict[str, Any]:
    """Compare one stock against its official industry cohort.

    Each row: market, symbol, name, industry, adjusted_closes (chronological).
    Uses cross-market peers in the same normalized official industry.
    """
    targets = [r for r in universe if str(r.get("symbol")) == str(symbol)
               and (market is None or r.get("market") == market)]
    if len(targets) != 1:
        return {"status": "target_missing_or_ambiguous", "symbol": symbol, "peers": []}
    target = targets[0]
    industry = target.get("industry")
    if not industry:
        return {"status": "industry_unconfirmed", "symbol": symbol, "peers": []}
    cohort = [r for r in universe if r.get("industry") == industry
              and str(r.get("symbol")) != str(symbol)
              and len(r.get("adjusted_closes", [])) >= 61]
    own = target.get("adjusted_closes", [])
    own20, own60 = _return(own, 20), _return(own, 60)
    if own20 is None or own60 is None:
        return {"status": "insufficient_target_history", "symbol": symbol, "industry": industry, "peers": []}

    peer_metrics = []
    for peer in cohort:
        r20, r60 = _return(peer["adjusted_closes"], 20), _return(peer["adjusted_closes"], 60)
        if r20 is None or r60 is None:
            continue
        corr = _correlation(_daily_returns(own), _daily_returns(peer["adjusted_closes"]))
        peer_metrics.append({"market": peer.get("market"), "symbol": str(peer["symbol"]),
                             "name": peer.get("name"), "return20": r20,
                             "return60": r60, "correlation60": corr})
    if len(peer_metrics) < min_peers:
        return {"status": "insufficient_peer_sample", "symbol": symbol, "industry": industry,
                "peer_count": len(peer_metrics), "minimum_required": min_peers, "peers": peer_metrics}

    median20 = median(p["return20"] for p in peer_metrics)
    median60 = median(p["return60"] for p in peer_metrics)
    rank = 1 + sum(p["return20"] > own20 for p in peer_metrics)
    sorted_returns = sorted(p["return20"] for p in peer_metrics)
    percentile = sum(v <= own20 for v in sorted_returns) / len(sorted_returns) * 100
    return {
        "status": "ok", "symbol": str(symbol), "market": target.get("market"),
        "industry": industry, "peer_count": len(peer_metrics),
        "return20": own20, "peer_median20": median20,
        "relative_strength20": own20 - median20,
        "return60": own60, "peer_median60": median60,
        "relative_strength60": own60 - median60,
        "peer_rank20": rank, "peer_percentile20": percentile,
        "peer_breadth20": sum(p["return20"] > 0 for p in peer_metrics) / len(peer_metrics),
        "peers": sorted(peer_metrics, key=lambda p: p["return20"], reverse=True),
        "method": "equal_weight_peer_median; adjusted_close_returns; same_official_industry",
    }
