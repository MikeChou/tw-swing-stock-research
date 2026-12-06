"""SQLite persistence for normalized TWSE/TPEx historical daily prices.

This is a local durable store for development and controlled backfills. It does
not imply that GitHub Actions artifacts are a production database.
"""
from __future__ import annotations

import math
import sqlite3
from datetime import date
from pathlib import Path
from typing import Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS historical_prices (
    market TEXT NOT NULL CHECK (market IN ('TWSE', 'TPEx')),
    symbol TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    open REAL NOT NULL,
    high REAL NOT NULL,
    low REAL NOT NULL,
    close REAL NOT NULL,
    volume_shares REAL NOT NULL,
    turnover_twd REAL NOT NULL,
    change REAL,
    trade_count REAL,
    source_note TEXT NOT NULL DEFAULT '',
    source_endpoint TEXT NOT NULL,
    price_adjustment TEXT NOT NULL CHECK (price_adjustment IN ('unadjusted', 'adjusted')),
    source_period TEXT NOT NULL,
    source_volume_unit TEXT,
    source_turnover_unit TEXT,
    PRIMARY KEY (market, symbol, trade_date)
);
CREATE INDEX IF NOT EXISTS idx_historical_prices_date
    ON historical_prices (trade_date);
CREATE INDEX IF NOT EXISTS idx_historical_prices_symbol_date
    ON historical_prices (market, symbol, trade_date);
"""


def _validate_row(row: dict) -> None:
    required = (
        "market", "symbol", "trade_date", "open", "high", "low", "close",
        "volume_shares", "turnover_twd", "source_endpoint", "price_adjustment",
        "source_period",
    )
    missing = [key for key in required if row.get(key) is None or row.get(key) == ""]
    if missing:
        raise ValueError("historical price row missing required fields: " + ", ".join(missing))
    if row["market"] not in {"TWSE", "TPEx"}:
        raise ValueError(f"unsupported market: {row['market']}")
    try:
        parsed_date = date.fromisoformat(str(row["trade_date"]))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"trade_date must be a real ISO YYYY-MM-DD date: {row['trade_date']}") from exc
    if parsed_date.isoformat() != str(row["trade_date"]):
        raise ValueError(f"trade_date must be canonical ISO YYYY-MM-DD: {row['trade_date']}")
    if row["price_adjustment"] not in {"unadjusted", "adjusted"}:
        raise ValueError(f"invalid price_adjustment: {row['price_adjustment']}")
    for key in ("open", "high", "low", "close", "volume_shares", "turnover_twd"):
        value = row[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
        if key in {"open", "high", "low", "close"} and value <= 0:
            raise ValueError(f"{key} must be positive")
        if key in {"volume_shares", "turnover_twd"} and value < 0:
            raise ValueError(f"{key} must be non-negative")
    if row["high"] < max(row["open"], row["close"], row["low"]):
        raise ValueError("high is inconsistent with OHLC")
    if row["low"] > min(row["open"], row["close"], row["high"]):
        raise ValueError("low is inconsistent with OHLC")


class HistoricalPriceStore:
    """SQLite store keyed by market + symbol + trade date."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def upsert_rows(self, rows: Iterable[dict]) -> dict:
        rows = list(rows)
        keys = set()
        for row in rows:
            _validate_row(row)
            key = (row["market"], str(row["symbol"]), row["trade_date"])
            if key in keys:
                raise ValueError(f"duplicate key in input batch: {key}")
            keys.add(key)

        columns = (
            "market", "symbol", "trade_date", "open", "high", "low", "close",
            "volume_shares", "turnover_twd", "change", "trade_count", "source_note",
            "source_endpoint", "price_adjustment", "source_period",
            "source_volume_unit", "source_turnover_unit",
        )
        placeholders = ", ".join("?" for _ in columns)
        updates = ", ".join(f"{column}=excluded.{column}" for column in columns[3:])
        sql = (
            f"INSERT INTO historical_prices ({', '.join(columns)}) "
            f"VALUES ({placeholders}) ON CONFLICT(market, symbol, trade_date) "
            f"DO UPDATE SET {updates}"
        )
        inserted = updated = 0
        with self._connect() as connection:
            for row in rows:
                key = (row["market"], str(row["symbol"]), row["trade_date"])
                exists = connection.execute(
                    "SELECT 1 FROM historical_prices WHERE market=? AND symbol=? AND trade_date=?",
                    key,
                ).fetchone() is not None
                values = []
                for column in columns:
                    value = row.get(column)
                    if column == "symbol" and value is not None:
                        value = str(value)
                    if column in {"source_note"}:
                        value = value or ""
                    values.append(value)
                connection.execute(sql, values)
                if exists:
                    updated += 1
                else:
                    inserted += 1
        return {"processed": len(rows), "inserted": inserted, "updated": updated}

    def get_history(self, market: str, symbol: str, start_date: str | None = None,
                    end_date: str | None = None) -> list[dict]:
        clauses = ["market=?", "symbol=?"]
        params: list = [market, str(symbol)]
        if start_date:
            clauses.append("trade_date>=?")
            params.append(start_date)
        if end_date:
            clauses.append("trade_date<=?")
            params.append(end_date)
        query = (
            "SELECT * FROM historical_prices WHERE " + " AND ".join(clauses)
            + " ORDER BY trade_date"
        )
        with self._connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def coverage(self) -> list[dict]:
        query = """
            SELECT market, COUNT(*) AS row_count, COUNT(DISTINCT symbol) AS symbol_count,
                   MIN(trade_date) AS first_trade_date, MAX(trade_date) AS last_trade_date
            FROM historical_prices
            GROUP BY market ORDER BY market
        """
        with self._connect() as connection:
            return [dict(row) for row in connection.execute(query).fetchall()]
