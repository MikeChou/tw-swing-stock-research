from dataclasses import dataclass
from math import isfinite
from typing import Any, Iterable


@dataclass
class Exclusion:
    market: str
    symbol: str
    reason: str


@dataclass
class ValidationResult:
    accepted: list[dict[str, Any]]
    excluded: list[Exclusion]

    @property
    def ignored_count(self) -> int:
        return len(self.excluded)


def _number(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not text or text in {"-", "--", "N/A", "null"}:
        return None
    try:
        number = float(text)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def validate_daily_rows(rows: Iterable[dict[str, Any]], market: str) -> ValidationResult:
    """Validate normalized OHLCV rows; reject bad rows without stopping the batch."""
    accepted: list[dict[str, Any]] = []
    excluded: list[Exclusion] = []
    for row in rows:
        symbol = str(row.get("symbol", "")).strip()
        reason = None
        if not symbol:
            reason = "missing_symbol"
        else:
            values = {key: _number(row.get(key)) for key in ("open", "high", "low", "close", "volume")}
            if any(value is None for value in values.values()):
                reason = "missing_or_non_numeric_ohlcv"
            elif any(values[key] <= 0 for key in ("open", "high", "low", "close")):
                reason = "non_positive_price"
            elif values["volume"] < 0:
                reason = "negative_volume"
            elif values["high"] < values["low"]:
                reason = "high_below_low"
            elif values["high"] < max(values["open"], values["close"]) or values["low"] > min(values["open"], values["close"]):
                reason = "ohlc_out_of_range"
        if reason:
            excluded.append(Exclusion(market=market, symbol=symbol or "UNKNOWN", reason=reason))
        else:
            clean = dict(row)
            for key in ("open", "high", "low", "close", "volume"):
                clean[key] = _number(row[key])
            clean["market"] = market
            accepted.append(clean)
    return ValidationResult(accepted, excluded)
