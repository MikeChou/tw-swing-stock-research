"""End-to-end S0 pipeline: strict source assembly followed by explainable scoring."""
from __future__ import annotations

from typing import Any

from .data_assembler import assemble_score_inputs
from .research_output import build_research_watchlist


def build_s0_research_result(
    *,
    securities: list[dict[str, Any]],
    prices: list[dict[str, Any]],
    market_trade_dates: dict[str, list[str]],
    institutional: list[dict[str, Any]],
    revenue: list[dict[str, Any]],
    valuation: list[dict[str, Any]],
    industry: list[dict[str, Any]],
    as_of_date: str,
    as_of_timestamp: str,
    limit: int = 5,
) -> dict[str, Any]:
    """Assemble point-in-time inputs and score only fully eligible securities.

    Exclusions from the assembler are preserved and combined with scoring
    exclusions. Missing source values are never filled or converted to zero.
    """
    assembled = assemble_score_inputs(
        securities=securities,
        prices=prices,
        market_trade_dates=market_trade_dates,
        institutional=institutional,
        revenue=revenue,
        valuation=valuation,
        industry=industry,
        as_of_date=as_of_date,
        as_of_timestamp=as_of_timestamp,
    )
    scored = build_research_watchlist(assembled["records"], limit=limit)
    combined_exclusions = assembled["excluded"] + scored["excluded"]
    return {
        **scored,
        "as_of_date": as_of_date,
        "as_of_timestamp": as_of_timestamp,
        "source_eligible_count": assembled["eligible_count"],
        "source_excluded_count": assembled["excluded_count"],
        "eligible_count": scored["eligible_count"],
        "ignored_count": len(combined_exclusions),
        "excluded": combined_exclusions,
        "source_provenance": {
            row["symbol"]: row["provenance"] for row in assembled["records"]
        },
        "markets": {
            market: {
                "scored": sum(1 for item in scored["items"] if item["market"] == market),
                "source_eligible": sum(1 for row in assembled["records"] if row["market"] == market),
                "excluded": sum(1 for row in combined_exclusions if row.get("market") == market),
            }
            for market in ("TWSE", "TPEX")
        },
    }
