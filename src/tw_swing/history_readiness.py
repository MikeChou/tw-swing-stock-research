"""Audit whether stored histories meet the minimum prerequisites for RS studies."""
from __future__ import annotations


def audit_history_readiness(store, securities: list[dict], minimum_observations: int = 61) -> dict:
    if minimum_observations < 2:
        raise ValueError("minimum_observations must be at least 2")
    results = []
    for security in securities:
        market = security["market"]
        symbol = str(security["symbol"])
        rows = store.get_history(market, symbol)
        dates = sorted({row["trade_date"] for row in rows})
        adjustments = sorted({row["price_adjustment"] for row in rows})
        adjusted_count = sum(1 for row in rows if row["price_adjustment"] == "adjusted")
        blockers = []
        if len(dates) < minimum_observations:
            blockers.append("insufficient_observations")
        if adjusted_count < minimum_observations:
            blockers.append("insufficient_adjusted_prices")
        results.append({
            "market": market,
            "symbol": symbol,
            "row_count": len(rows),
            "unique_trade_dates": len(dates),
            "first_trade_date": dates[0] if dates else None,
            "last_trade_date": dates[-1] if dates else None,
            "price_adjustment_types": adjustments,
            "adjusted_observations": adjusted_count,
            "rs20_rs60_ready": not blockers,
            "blockers": blockers,
        })
    return {
        "minimum_observations": minimum_observations,
        "security_count": len(results),
        "ready_count": sum(1 for item in results if item["rs20_rs60_ready"]),
        "blocked_count": sum(1 for item in results if not item["rs20_rs60_ready"]),
        "items": results,
        "warning": "Readiness is a data prerequisite check only; it does not calculate RS or validate corporate-action factors.",
    }
