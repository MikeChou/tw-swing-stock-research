"""Build a date-stamped observed ordinary-share universe from official snapshots.

This is NOT a complete exchange security master: securities absent from a
daily snapshot (e.g. no-trade/suspended names) are not inferred to be delisted.
"""
from __future__ import annotations

from collections import Counter


def build_observed_universe(snapshot: dict) -> dict:
    markets = snapshot.get("markets")
    if not isinstance(markets, dict) or not markets:
        raise ValueError("snapshot has no market data")
    securities = []
    exclusions = []
    summary = {}
    seen = set()
    for market in ("TWSE", "TPEX", "TPEx"):
        block = markets.get(market)
        if block is None:
            continue
        normalized_market = "TPEx" if market == "TPEX" else market
        trade_date = block.get("trade_date")
        if not trade_date:
            raise ValueError(f"{market}: missing trade_date")
        rows = block.get("rows")
        if not isinstance(rows, list):
            raise ValueError(f"{market}: rows must be a list")
        accepted = 0
        reasons = Counter()
        for row in rows:
            symbol = str(row.get("symbol") or "").strip()
            if not symbol.isdigit() or len(symbol) != 4 or symbol.startswith("00"):
                exclusions.append({"market": normalized_market, "symbol": symbol or "UNKNOWN",
                                   "reason": "not_four_digit_quote_candidate"})
                reasons["not_four_digit_common_share_candidate"] += 1
                continue
            key = (normalized_market, symbol)
            if key in seen:
                exclusions.append({"market": normalized_market, "symbol": symbol,
                                   "reason": "duplicate_symbol_in_snapshot"})
                reasons["duplicate_symbol_in_snapshot"] += 1
                continue
            seen.add(key)
            securities.append({
                "market": normalized_market,
                "symbol": symbol,
                "name": str(row.get("name") or "").strip(),
                "snapshot_trade_date": trade_date,
                "membership_status": "observed_four_digit_quote_candidate_unclassified",
                "industry": None,
                "industry_status": "unverified",
                "instrument_type": "unclassified",
                "instrument_type_status": "not_verified_by_official_instrument_catalog",
                "source": "TWSE_STOCK_DAY_ALL" if normalized_market == "TWSE"
                          else "TPEx_tpex_mainboard_daily_close_quotes",
            })
            accepted += 1
        summary[normalized_market] = {
            "trade_date": trade_date,
            "source_rows": len(rows),
            "observed_candidates": accepted,
            "excluded": dict(reasons),
        }
    if not securities:
        raise ValueError("no ordinary-share candidates found in snapshot")
    securities.sort(key=lambda row: (row["market"], row["symbol"]))
    return {
        "universe_type": "observed_four_digit_quote_candidates",
        "complete_security_master": False,
        "industry_classification_complete": False,
        "securities": securities,
        "summary": summary,
        "exclusions": exclusions,
    }
