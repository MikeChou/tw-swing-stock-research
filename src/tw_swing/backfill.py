"""Safe, resumable monthly history backfill helpers."""
from __future__ import annotations

from datetime import date


def iter_months(start_month: str, end_month: str) -> list[str]:
    """Return inclusive YYYY-MM months; reject malformed or reversed ranges."""
    def parse(value: str) -> tuple[int, int]:
        try:
            parsed = date.fromisoformat(value + "-01")
        except (TypeError, ValueError) as exc:
            raise ValueError(f"month must be YYYY-MM: {value!r}") from exc
        if len(value) != 7:
            raise ValueError(f"month must be YYYY-MM: {value!r}")
        return parsed.year, parsed.month

    start_year, start_num = parse(start_month)
    end_year, end_num = parse(end_month)
    if (start_year, start_num) > (end_year, end_num):
        raise ValueError("start_month must not be after end_month")
    months = []
    year, month = start_year, start_num
    while (year, month) <= (end_year, end_num):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return months


def checkpoint_key(market: str, symbol: str, year_month: str) -> str:
    if market not in {"TWSE", "TPEx"}:
        raise ValueError(f"unsupported market: {market}")
    if not str(symbol).strip():
        raise ValueError("symbol is required")
    # Delimiter is safe because the fields are constrained identifiers.
    return f"{market}|{str(symbol).strip()}|{year_month}"
