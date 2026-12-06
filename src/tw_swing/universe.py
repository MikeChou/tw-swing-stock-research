"""Build a date-stamped observed ordinary-share universe from official snapshots.

This is NOT a complete exchange security master: securities absent from a
daily snapshot (e.g. no-trade/suspended names) are not inferred to be delisted.
"""
from __future__ import annotations

from collections import Counter

from .quality import validate_daily_rows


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


def build_verified_universe(snapshot: dict, security_masters: dict) -> dict:
    """Intersect valid daily quotes with official issuer masters and known ordinary shares."""
    quote_markets = snapshot.get("markets")
    master_markets = security_masters.get("markets")
    if not isinstance(quote_markets, dict) or not isinstance(master_markets, dict):
        raise ValueError("snapshot_and_security_master_markets_required")

    securities = []
    exclusions = []
    summary = {}
    for market, master_market in (("TWSE", "TWSE"), ("TPEX", "TPEx")):
        normalized_market = master_market
        quote_block = quote_markets.get(market)
        master_block = master_markets.get(master_market)
        if quote_block is None or master_block is None:
            raise ValueError(f"{market}: quote and official master are both required")
        trade_date = quote_block.get("trade_date")
        if not trade_date:
            raise ValueError(f"{market}: missing trade_date")
        master_rows = master_block.get("rows")
        if not isinstance(master_rows, list) or not master_rows:
            raise ValueError(f"{market}: official master rows are missing")

        ordinary = {
            str(row.get("symbol", "")).strip(): row
            for row in master_rows
            if row.get("instrument_type") == "ordinary_share"
        }
        raw_quotes = quote_block.get("rows")
        if not isinstance(raw_quotes, list):
            raise ValueError(f"{market}: quote rows must be a list")
        four_digit_quotes = [
            row for row in raw_quotes
            if str(row.get("symbol", "")).strip().isdigit()
            and len(str(row.get("symbol", "")).strip()) == 4
        ]
        non_four_digit_quote_count = len(raw_quotes) - len(four_digit_quotes)
        validated = validate_daily_rows(four_digit_quotes, normalized_market)
        valid_quotes = {}
        for row in validated.accepted:
            symbol = str(row.get("symbol", "")).strip()
            if symbol in valid_quotes:
                raise ValueError(f"{market}: duplicate valid quote for {symbol}")
            valid_quotes[symbol] = row

        matched = sorted(set(ordinary) & set(valid_quotes))
        quote_without_master = sorted(set(valid_quotes) - set(ordinary))
        master_without_quote = sorted(set(ordinary) - set(valid_quotes))
        for symbol in quote_without_master:
            exclusions.append({"market": normalized_market, "symbol": symbol,
                               "reason": "not_confirmed_ordinary_share_in_official_master"})
        for item in validated.excluded:
            exclusions.append({"market": normalized_market, "symbol": item.symbol,
                               "reason": f"invalid_daily_quote:{item.reason}"})

        for symbol in matched:
            master = ordinary[symbol]
            quote = valid_quotes[symbol]
            if not master.get("industry_code") or not master.get("industry_name"):
                exclusions.append({"market": normalized_market, "symbol": symbol,
                                   "reason": "missing_verified_industry_classification"})
                continue
            securities.append({
                "market": normalized_market,
                "symbol": symbol,
                "name": master.get("name") or quote.get("name"),
                "industry_code": master["industry_code"],
                "industry_name": master["industry_name"],
                "industry_dictionary_version": master.get("industry_dictionary_version"),
                "instrument_type": "ordinary_share",
                "membership_status": "verified_in_official_master_and_daily_quote",
                "snapshot_trade_date": trade_date,
                "open": quote["open"], "high": quote["high"], "low": quote["low"],
                "close": quote["close"], "volume": quote["volume"],
                "turnover": quote.get("turnover"),
                "source": quote.get("source") or (
                    "TWSE_STOCK_DAY_ALL" if normalized_market == "TWSE"
                    else "TPEx_tpex_mainboard_daily_close_quotes"
                ),
            })
        summary[master_market] = {
            "trade_date": trade_date,
            "official_master_rows": len(master_rows),
            "ordinary_share_master_rows": len(ordinary),
            "raw_daily_quote_rows": len(raw_quotes),
            "four_digit_quote_candidate_rows": len(four_digit_quotes),
            "non_four_digit_quote_rows": non_four_digit_quote_count,
            "valid_daily_quote_rows": len(valid_quotes),
            "verified_intersection": len(matched) - sum(
                1 for symbol in matched
                if not ordinary[symbol].get("industry_code")
                or not ordinary[symbol].get("industry_name")
            ),
            "master_without_valid_quote_count": len(master_without_quote),
            "quote_without_ordinary_master_count": len(quote_without_master),
            "invalid_daily_quote_count": len(validated.excluded),
            "industry_classification_complete": all(
                row.get("instrument_type") == "TDR"
                or (row.get("industry_code") and row.get("industry_name"))
                for row in master_rows
            ),
            "instrument_type_classification_complete": all(
                row.get("instrument_type") != "unclassified" for row in master_rows
            ),
        }

    if not securities:
        raise ValueError("no_verified_ordinary_share_intersection")
    securities.sort(key=lambda row: (row["market"], row["symbol"]))
    return {
        "universe_type": "verified_ordinary_share_snapshot_intersection",
        "complete_security_master": all(
            len(master_markets.get(market, {}).get("rows", [])) > 0
            for market in ("TWSE", "TPEx")
        ),
        "instrument_type_classification_complete": all(
            summary[market]["instrument_type_classification_complete"]
            for market in ("TWSE", "TPEx")
        ),
        "industry_classification_complete": all(
            summary[market]["industry_classification_complete"]
            for market in ("TWSE", "TPEx")
        ),
        "securities": securities,
        "summary": summary,
        "exclusions": exclusions,
    }
