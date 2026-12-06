"""Market-isolated industry strength aggregation from validated stock RS metrics."""
from __future__ import annotations
import math
from collections import defaultdict

def aggregate_industry_strength(stock_metrics, min_members=3):
    """Aggregate median RS and positive-stock breadth by market/industry/version.

    Each record requires market, symbol, industry_code, industry_dictionary_version,
    relative_20, relative_60. Rows with missing/non-finite metrics are excluded.
    Market and industry version are part of the grouping key; never cross-merge.
    """
    if min_members < 1:
        raise ValueError("min_members must be at least 1")
    groups = defaultdict(list)
    seen = set()
    for row in stock_metrics:
        market = row.get("market")
        if market not in {"TWSE", "TPEx"}:
            raise ValueError(f"unsupported market: {market}")
        symbol = str(row.get("symbol") or "").strip()
        code = str(row.get("industry_code") or "").strip()
        version = str(row.get("industry_dictionary_version") or "").strip()
        if not symbol or not code or not version:
            continue
        identity = (market, symbol)
        if identity in seen:
            raise ValueError(f"duplicate stock metric: {identity}")
        seen.add(identity)
        try:
            r20, r60 = float(row["relative_20"]), float(row["relative_60"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(r20) or not math.isfinite(r60):
            continue
        groups[(market, code, version)].append((symbol, r20, r60))
    result = []
    for (market, code, version), members in sorted(groups.items()):
        if len(members) < min_members:
            continue
        values20 = sorted(item[1] for item in members)
        values60 = sorted(item[2] for item in members)
        n = len(members)
        result.append({
            "market": market, "industry_code": code,
            "industry_dictionary_version": version, "member_count": n,
            "median_relative_20": values20[n // 2] if n % 2 else (values20[n//2-1] + values20[n//2]) / 2,
            "median_relative_60": values60[n // 2] if n % 2 else (values60[n//2-1] + values60[n//2]) / 2,
            "positive_breadth_20": sum(value > 0 for value in values20) / n,
            "positive_breadth_60": sum(value > 0 for value in values60) / n,
            "leaders": [symbol for symbol, _, _ in sorted(members, key=lambda item: (item[1], item[2]), reverse=True)[:5]],
        })
    return sorted(result, key=lambda row: (row["market"], -row["median_relative_20"], -row["median_relative_60"]))