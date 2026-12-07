"""Strict point-in-time assembly of normalized S0 scoring inputs.

This layer joins source records only when market, symbol, trading date and
availability constraints match. It never fills missing fundamentals, valuation,
industry metrics, prices or institutional observations with zeros.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, datetime
from math import isfinite
from typing import Any


def _key(row: dict) -> tuple[str, str]:
    market = row.get("market")
    symbol = str(row.get("symbol") or "").strip()
    if market not in {"TWSE", "TPEx", "TPEX"} or not symbol:
        raise ValueError("invalid_market_or_symbol")
    return ("TPEX" if market in {"TPEx", "TPEX"} else "TWSE"), symbol


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"missing_or_invalid_{field}")
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"missing_or_invalid_{field}") from None
    if not isfinite(result):
        raise ValueError(f"missing_or_invalid_{field}")
    return result


def _available(row: dict, cutoff: str) -> bool:
    available = row.get("available_at")
    if not available:
        return False
    try:
        return datetime.fromisoformat(str(available).replace("Z", "+00:00")) <= datetime.fromisoformat(cutoff.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False


def assemble_score_inputs(*, securities: list[dict], prices: list[dict],
                          market_trade_dates: dict[str, list[str]],
                          institutional: list[dict], revenue: list[dict],
                          valuation: list[dict], industry: list[dict],
                          as_of_date: str, as_of_timestamp: str) -> dict:
    """Return eligible normalized records and explicit exclusions.

    Revenue trend is accepted only as an explicit source-derived value in the
    valuation/fundamental snapshot; this module does not invent its formula.
    """
    groups = defaultdict(lambda: {"prices": [], "flows": [], "revenue": [], "valuation": [], "industry": []})
    exclusions = []
    for kind, rows in (("prices", prices), ("flows", institutional), ("revenue", revenue),
                       ("valuation", valuation), ("industry", industry)):
        for row in rows:
            try:
                key = _key(row)
            except ValueError as exc:
                exclusions.append({"kind": kind, "symbol": row.get("symbol"), "reason": str(exc)})
                continue
            groups[key][kind].append(row)

    output = []
    for security in securities:
        try:
            key = _key(security)
            market, symbol = key
            if security.get("listing_status") != "listed" or security.get("instrument_type") != "common_stock":
                raise ValueError("security_not_verified_active_common_stock")
            cutoff = as_of_timestamp
            dates = sorted(set(market_trade_dates.get(market, [])))
            dates = [d for d in dates if d <= as_of_date]
            if len(dates) < 60:
                raise ValueError("insufficient_market_trade_calendar")
            target_dates = dates[-60:]
            selected_price_rows = [r for r in groups[key]["prices"] if r.get("trade_date") in target_dates]
            price_dates = [r.get("trade_date") for r in selected_price_rows]
            if len(price_dates) != len(set(price_dates)):
                raise ValueError("duplicate_price_trade_date")
            price_rows = {r.get("trade_date"): r for r in selected_price_rows}
            if set(price_rows) != set(target_dates):
                raise ValueError("incomplete_60_session_price_history")
            ordered_prices = [price_rows[d] for d in target_dates]
            def _price_close(row):
                adjusted = row.get("adjusted_close")
                if adjusted is not None:
                    if row.get("event_history_completeness") != "certified" or not row.get("adjustment_method_version"):
                        raise ValueError("uncertified_adjusted_close")
                    return _number(adjusted, "adjusted_close")
                return _number(row.get("close"), "close")
            closes = [_price_close(r) for r in ordered_prices]
            volumes = [_number(r.get("volume_shares"), "volume") for r in ordered_prices]
            if any(x <= 0 for x in closes) or any(x < 0 for x in volumes):
                raise ValueError("invalid_price_or_volume")

            flow_rows = [r for r in groups[key]["flows"] if r.get("trade_date") in dates[-20:] and _available(r, cutoff)]
            flow_dates = [r.get("trade_date") for r in flow_rows]
            if len(flow_dates) != len(set(flow_dates)):
                raise ValueError("duplicate_institutional_trade_date")
            flow_by_date = {r.get("trade_date"): r for r in flow_rows}
            if len(flow_by_date) != 20 or set(flow_by_date) != set(dates[-20:]):
                raise ValueError("incomplete_20_session_institutional_history")
            flows = [flow_by_date[d] for d in dates[-20:]]
            components = []
            for row in flows:
                vals = [_number(row.get(field), field) for field in ("foreign_net", "trust_net", "dealer_net")]
                total = _number(row.get("total_net"), "total_net")
                if abs(sum(vals) - total) > 1:
                    raise ValueError("institutional_total_mismatch")
                components.append(vals)
            sums5 = [sum(row[i] for row in components[-5:]) for i in range(3)]
            sums20 = [sum(row[i] for row in components) for i in range(3)]

            rev_rows = [r for r in groups[key]["revenue"] if r.get("revenue_month") and
                        str(r["revenue_month"])[:7] <= as_of_date[:7] and _available(r, cutoff)]
            rev_rows.sort(key=lambda r: r["revenue_month"])
            if len(rev_rows) < 3:
                raise ValueError("insufficient_point_in_time_revenue_history")
            latest3 = rev_rows[-3:]
            months = [str(r["revenue_month"])[:7] for r in latest3]
            if len(set(months)) != 3:
                raise ValueError("duplicate_revenue_month")
            month_ordinals = [int(m[:4]) * 12 + int(m[5:7]) for m in months]
            if month_ordinals[1] - month_ordinals[0] != 1 or month_ordinals[2] - month_ordinals[1] != 1:
                raise ValueError("nonconsecutive_revenue_months")
            revenue_yoy = _number(latest3[-1].get("revenue_yoy_pct"), "revenue_yoy")
            trend = _number(latest3[-1].get("revenue_3m_trend"), "revenue_3m_trend")

            valuation_rows = [r for r in groups[key]["valuation"] if _available(r, cutoff)]
            if not valuation_rows:
                raise ValueError("missing_point_in_time_valuation")
            val = max(valuation_rows, key=lambda r: r["available_at"])
            pe, eps = _number(val.get("pe"), "pe"), _number(val.get("eps"), "eps")

            industry_rows = [r for r in groups[key]["industry"] if r.get("trade_date") == as_of_date and r.get("certified") is True]
            if not industry_rows:
                raise ValueError("missing_certified_industry_relative_strength")
            if len(industry_rows) != 1:
                raise ValueError("duplicate_certified_industry_snapshot")
            ind = industry_rows[0]
            sector_rs20 = _number(ind.get("sector_rs20"), "sector_rs20")
            breadth = _number(ind.get("sector_breadth"), "sector_breadth")
            if not 0 <= breadth <= 1:
                raise ValueError("sector_breadth_out_of_range")

            output.append({"market": market, "symbol": symbol, "name": security.get("name"),
                           "trade_date": as_of_date, "score_inputs": {
                "closes": closes, "volumes": volumes, "sector_rs20": sector_rs20,
                "sector_breadth": breadth, "revenue_yoy": revenue_yoy,
                "revenue_3m_trend": trend, "foreign_net_5": sums5[0],
                "trust_net_5": sums5[1], "dealer_net_5": sums5[2],
                "foreign_net_20": sums20[0], "trust_net_20": sums20[1],
                "dealer_net_20": sums20[2], "pe": pe, "eps": eps},
                "provenance": {"price_sessions": target_dates, "institutional_sessions": dates[-20:],
                               "revenue_months": [r["revenue_month"] for r in latest3],
                               "valuation_available_at": val["available_at"],
                               "industry_trade_date": as_of_date}})
        except (KeyError, TypeError, ValueError) as exc:
            exclusions.append({"market": security.get("market"), "symbol": security.get("symbol"),
                               "reason": str(exc) or "invalid_candidate_inputs"})
    return {"as_of_date": as_of_date, "as_of_timestamp": as_of_timestamp,
            "eligible_count": len(output), "excluded_count": len(exclusions),
            "records": output, "excluded": exclusions}
