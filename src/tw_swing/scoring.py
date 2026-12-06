from dataclasses import dataclass, asdict
from math import isfinite
from typing import Any
from .indicators import sma, rsi, macd

WEIGHTS = {"sector": 20, "fundamental": 25, "flow": 20, "technical": 20, "risk": 15}


@dataclass
class Score:
    total: float
    sector: float
    fundamental: float
    flow: float
    technical: float
    risk: float
    flags: list[str]
    details: dict[str, Any]

    def as_dict(self):
        return asdict(self)


def _clip(value: float, cap: float) -> float:
    return max(0.0, min(cap, value))


def score_stock(closes: list[float], volumes: list[float], *, sector_rs20: float | None,
                revenue_yoy: float | None, revenue_3m_trend: float | None,
                foreign_net_5: float | None, trust_net_5: float | None,
                dealer_net_5: float | None, foreign_net_20: float | None,
                trust_net_20: float | None, dealer_net_20: float | None,
                pe: float | None, eps: float | None,
                sector_breadth: float | None = None) -> Score:
    """Transparent provisional baseline. Rules are not backtested."""
    if len(closes) < 60 or len(volumes) < 21:
        raise ValueError("insufficient_price_history")
    required = [sector_rs20, revenue_yoy, revenue_3m_trend, foreign_net_5,
                trust_net_5, dealer_net_5, foreign_net_20, trust_net_20,
                dealer_net_20, pe, eps]
    if any(value is None for value in required):
        raise ValueError("missing_required_scoring_input")
    numeric_inputs = closes + volumes + required + ([sector_breadth] if sector_breadth is not None else [])
    if any(not isinstance(value, (int, float)) or not isfinite(value) for value in numeric_inputs):
        raise ValueError("non_finite_or_non_numeric_scoring_input")
    if any(value <= 0 for value in closes) or any(value < 0 for value in volumes):
        raise ValueError("invalid_price_or_volume")
    if sector_breadth is not None and not 0 <= sector_breadth <= 1:
        raise ValueError("sector_breadth_out_of_range")

    flags: list[str] = []
    ma20, ma60 = sma(closes, 20), sma(closes, 60)
    rsi14 = rsi(closes, 14)
    macd_values = macd(closes)
    avg_volume = sum(volumes[-21:-1]) / 20
    volume_ratio = volumes[-1] / avg_volume if avg_volume > 0 else None

    sector_score = _clip(10 + sector_rs20 * 100, 20)
    if sector_breadth is not None:
        sector_score = _clip(sector_score + (sector_breadth - 0.5) * 10, 20)
    fundamental_score = _clip(12 + revenue_yoy * 20 + revenue_3m_trend * 8, 25)
    flow5 = foreign_net_5 + trust_net_5 + dealer_net_5
    flow20 = foreign_net_20 + trust_net_20 + dealer_net_20
    flow_score = _clip(10 + (3 if flow5 > 0 else -3) + (5 if flow20 > 0 else -5), 20)

    technical_score = 0.0
    technical_score += 6 if closes[-1] > ma20 else 0
    technical_score += 5 if ma20 > ma60 else 0
    technical_score += 4 if macd_values and macd_values[0] > macd_values[1] else 0
    technical_score += 3 if rsi14 is not None and 45 <= rsi14 <= 70 else 0
    technical_score += 2 if volume_ratio is not None and 1.2 <= volume_ratio <= 3.0 else 0

    risk_score = 15.0
    if eps <= 0:
        risk_score -= 7
        flags.append("負EPS／獲利風險")
    if pe <= 0:
        risk_score -= 4
        flags.append("本益比不可用")
    elif pe > 45:
        risk_score -= 3
        flags.append("估值偏高，需同業比較")
    if rsi14 is not None and rsi14 > 78:
        risk_score -= 4
        flags.append("RSI過熱／追價風險")
    if volume_ratio is not None and volume_ratio >= 3 and closes[-1] < closes[-2]:
        flags.append("爆量收黑／派發疑慮")
    recent_high = max(closes[-21:-1])
    if closes[-1] < recent_high and closes[-2] >= recent_high:
        flags.append("突破後跌回區間／假突破風險")

    risk_score = _clip(risk_score, 15)
    total = round(sector_score + fundamental_score + flow_score + technical_score + risk_score, 2)
    return Score(total, round(sector_score, 2), round(fundamental_score, 2),
                 round(flow_score, 2), round(technical_score, 2), round(risk_score, 2),
                 flags, {"ma20": ma20, "ma60": ma60, "rsi14": rsi14,
                         "macd": macd_values, "volume_ratio20": volume_ratio,
                         "flow5": flow5, "flow20": flow20, "model_version": "0.1-provisional"})
