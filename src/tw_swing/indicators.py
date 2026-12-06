from math import isfinite


def sma(values: list[float], period: int) -> float | None:
    if period <= 0:
        raise ValueError("period_must_be_positive")
    if len(values) < period:
        return None
    result = sum(values[-period:]) / period
    return result if isfinite(result) else None


def ema_series(values: list[float], period: int) -> list[float | None]:
    if period <= 0:
        raise ValueError("period_must_be_positive")
    if len(values) < period:
        return [None] * len(values)
    out: list[float | None] = [None] * (period - 1)
    current = sum(values[:period]) / period
    out.append(current)
    alpha = 2 / (period + 1)
    for value in values[period:]:
        current = value * alpha + current * (1 - alpha)
        out.append(current)
    return out


def rsi(values: list[float], period: int = 14) -> float | None:
    if period <= 0:
        raise ValueError("period_must_be_positive")
    if len(values) <= period:
        return None
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains = [max(x, 0.0) for x in changes]
    losses = [max(-x, 0.0) for x in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(changes)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)


def macd(values: list[float]) -> tuple[float, float, float] | None:
    if len(values) < 35:
        return None
    e12, e26 = ema_series(values, 12), ema_series(values, 26)
    dif = [a - b for a, b in zip(e12, e26) if a is not None and b is not None]
    sig = ema_series(dif, 9)
    if not dif or sig[-1] is None:
        return None
    return dif[-1], sig[-1], dif[-1] - sig[-1]
