"""Create a transparent daily snapshot watchlist; not a swing-trading signal."""
from __future__ import annotations
from .quality import validate_daily_rows


def build_snapshot_watchlist(payload: dict, limit: int = 30) -> dict:
    all_valid = []
    excluded = []
    market_status = {}
    for market, block in payload.get("markets", {}).items():
        rows = block.get("rows", [])
        # Exclude non-common-share instruments from this first preview.
        ordinary = [r for r in rows if str(r.get("symbol", "")).isdigit()
                    and len(str(r.get("symbol", ""))) == 4
                    and not str(r.get("symbol", "")).startswith("00")]
        validation = validate_daily_rows(ordinary, market)
        all_valid.extend(validation.accepted)
        excluded.extend({"market": e.market, "symbol": e.symbol, "reason": e.reason}
                        for e in validation.excluded)
        market_status[market] = {"trade_date": block.get("trade_date"),
                                  "source_rows": len(rows), "ordinary_share_rows": len(ordinary),
                                  "accepted": len(validation.accepted),
                                  "ignored": validation.ignored_count}
    if not all_valid:
        return {"status": "no_valid_rows", "ranking_type": "daily_snapshot_watchlist",
                "markets": market_status, "ignored_count": len(excluded), "items": [], "excluded": excluded}

    # A first inspection list ranks daily price change and liquidity separately.
    # It intentionally does NOT pretend to be the approved 100-point swing model.
    max_turnover = max((r.get("turnover") or 0) for r in all_valid) or 1
    items = []
    for row in all_valid:
        close, change, turnover = row.get("close"), row.get("change"), row.get("turnover")
        if close is None or change is None:
            excluded.append({"market": row["market"], "symbol": row["symbol"],
                             "reason": "missing_change_or_close_for_snapshot_ranking"})
            continue
        previous = close - change
        pct = (change / previous * 100) if previous > 0 else None
        liquidity_score = min(1.0, (turnover or 0) / max_turnover) * 30
        momentum_score = max(0.0, min(70.0, 35 + (pct or 0) * 7))
        items.append({**row, "daily_change_pct": round(pct, 3) if pct is not None else None,
                      "snapshot_score": round(momentum_score + liquidity_score, 2),
                      "ranking_note": "單日價量觀察分數；非100分波段選股評分"})
    items.sort(key=lambda x: (x["snapshot_score"], x.get("turnover") or 0), reverse=True)
    for index, item in enumerate(items[:limit], start=1):
        item["rank"] = index
    return {"status": "ok", "ranking_type": "daily_snapshot_watchlist",
            "warning": "僅供首輪資料驗收與觀察，不是波段買進訊號；尚未整合60日歷史、基本面與法人完整資料。",
            "markets": market_status, "ignored_count": len(excluded),
            "candidate_count": min(limit, len(items)), "items": items[:limit], "excluded": excluded}
