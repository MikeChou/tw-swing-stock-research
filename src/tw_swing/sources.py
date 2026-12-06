"""Official endpoint registry and source-field normalization helpers."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Endpoint:
    market: str
    dataset: str
    url: str
    freshness: str
    verified_status: str


ENDPOINTS = [
    Endpoint("TWSE", "daily_quotes", "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL", "latest snapshot", "official swagger listed; runtime call pending"),
    Endpoint("TPEx", "daily_quotes", "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes", "latest snapshot", "official swagger listed; runtime call pending"),
    Endpoint("TPEx", "institutional_flow", "https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading", "latest snapshot", "official swagger listed; runtime call pending"),
    Endpoint("TWSE", "index", "https://openapi.twse.com.tw/v1/exchangeReport/MI_INDEX", "latest snapshot", "official swagger listed; runtime call pending"),
]


def roc_date_to_iso(value: str) -> str:
    value = str(value).strip()
    if len(value) != 7 or not value.isdigit():
        raise ValueError("invalid_roc_date")
    year = int(value[:3]) + 1911
    return f"{year:04d}-{value[3:5]}-{value[5:7]}"


def normalize_twse_quote(row: dict) -> dict:
    return {
        "symbol": row.get("Code"), "name": row.get("Name"),
        "trade_date": roc_date_to_iso(row.get("Date", "")),
        "open": row.get("OpeningPrice"), "high": row.get("HighestPrice"),
        "low": row.get("LowestPrice"), "close": row.get("ClosingPrice"),
        "volume": row.get("TradeVolume"), "turnover": row.get("TradeValue"),
        "source": "TWSE_STOCK_DAY_ALL",
    }
