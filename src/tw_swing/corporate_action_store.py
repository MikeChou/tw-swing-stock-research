"""Auditable SQLite storage for normalized corporate-action source records.

Raw source payloads are immutable and deduplicated by a deterministic SHA-256
identity. This store is separate from historical_prices so event provenance
cannot be overwritten by a price refresh.
"""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from datetime import date
from pathlib import Path
from typing import Iterable


SCHEMA = """
CREATE TABLE IF NOT EXISTS corporate_action_events (
    event_id TEXT PRIMARY KEY,
    market TEXT NOT NULL CHECK (market IN ('TWSE', 'TPEx')),
    symbol TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    event_type TEXT NOT NULL,
    event_kind TEXT NOT NULL DEFAULT '',
    cash_dividend REAL,
    stock_dividend_ratio REAL,
    cash_increase_price REAL,
    cash_increase_ratio REAL,
    previous_close REAL,
    reference_price REAL,
    adjustment_factor REAL,
    source_endpoint TEXT NOT NULL,
    source_record_type TEXT NOT NULL,
    raw_payload_json TEXT NOT NULL,
    raw_payload_sha256 TEXT NOT NULL,
    captured_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_corporate_action_symbol_date
    ON corporate_action_events (market, symbol, effective_date);
CREATE INDEX IF NOT EXISTS idx_corporate_action_date
    ON corporate_action_events (effective_date);
"""


def _optional_number(value, field):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a finite non-negative number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite non-negative number") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{field} must be a finite non-negative number")
    return number


def _validate_event(event):
    required = ("market", "symbol", "effective_date", "event_type",
                "source_endpoint", "source_record_type")
    missing = [key for key in required if event.get(key) in (None, "")]
    if missing:
        raise ValueError("corporate action missing required fields: " + ", ".join(missing))
    if event["market"] not in {"TWSE", "TPEx"}:
        raise ValueError(f"unsupported market: {event['market']}")
    try:
        parsed = date.fromisoformat(str(event["effective_date"]))
    except (TypeError, ValueError) as exc:
        raise ValueError("effective_date must be a real ISO YYYY-MM-DD date") from exc
    if parsed.isoformat() != str(event["effective_date"]):
        raise ValueError("effective_date must be canonical ISO YYYY-MM-DD")
    if event["event_type"] not in {"cash_dividend", "stock_dividend",
                                    "cash_capital_increase", "ex_right_dividend",
                                    "capital_reduction", "par_value_change", "stock_split", "merger",
                                    "special_distribution"}:
        raise ValueError(f"unknown corporate action type: {event['event_type']}")
    for field in ("cash_dividend", "stock_dividend_ratio", "cash_increase_price",
                  "cash_increase_ratio", "previous_close", "reference_price",
                  "adjustment_factor"):
        _optional_number(event.get(field), field)
    previous, reference, factor = (event.get("previous_close"),
                                   event.get("reference_price"),
                                   event.get("adjustment_factor"))
    if (previous is None) != (reference is None):
        raise ValueError("previous_close and reference_price must be both present or both absent")
    if previous is not None and (previous <= 0 or reference <= 0):
        raise ValueError("previous_close and reference_price must be positive")
    if factor is not None and factor <= 0:
        raise ValueError("adjustment_factor must be positive")


class CorporateActionStore:
    """Append-only event store; exact source records are idempotent."""

    def __init__(self, database_path: str | Path):
        self.database_path = str(database_path)
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def insert_events(self, events: Iterable[dict]) -> dict:
        prepared = []
        seen = set()
        for item in events:
            if not isinstance(item, dict) or "event" not in item or "raw_payload" not in item:
                raise ValueError("each item requires event and raw_payload")
            event, raw = item["event"], item["raw_payload"]
            _validate_event(event)
            raw_json = json.dumps(raw, ensure_ascii=False, sort_keys=True,
                                  separators=(",", ":"), allow_nan=False)
            raw_hash = hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
            identity = {
                "market": event["market"], "symbol": str(event["symbol"]),
                "effective_date": event["effective_date"],
                "event_type": event["event_type"],
                "source_endpoint": event["source_endpoint"],
                "raw_payload_sha256": raw_hash,
            }
            event_id = hashlib.sha256(json.dumps(
                identity, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()
            if event_id in seen:
                raise ValueError(f"duplicate event in input batch: {event_id}")
            seen.add(event_id)
            prepared.append((event_id, event, raw_json, raw_hash))

        columns = ("event_id", "market", "symbol", "effective_date", "event_type",
                   "event_kind", "cash_dividend", "stock_dividend_ratio",
                   "cash_increase_price", "cash_increase_ratio", "previous_close",
                   "reference_price", "adjustment_factor", "source_endpoint",
                   "source_record_type", "raw_payload_json", "raw_payload_sha256")
        sql = f"INSERT OR IGNORE INTO corporate_action_events ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})"
        inserted = duplicates = 0
        with self._connect() as connection:
            for event_id, event, raw_json, raw_hash in prepared:
                values = [event_id, event["market"], str(event["symbol"]),
                          event["effective_date"], event["event_type"],
                          event.get("event_kind", ""), event.get("cash_dividend"),
                          event.get("stock_dividend_ratio"), event.get("cash_increase_price"),
                          event.get("cash_increase_ratio"), event.get("previous_close"),
                          event.get("reference_price"), event.get("adjustment_factor"),
                          event["source_endpoint"], event["source_record_type"],
                          raw_json, raw_hash]
                cursor = connection.execute(sql, values)
                if cursor.rowcount:
                    inserted += 1
                else:
                    duplicates += 1
        return {"processed": len(prepared), "inserted": inserted, "duplicates": duplicates}

    def get_events(self, market=None, symbol=None, start_date=None, end_date=None):
        clauses, params = [], []
        for field, value, operator in (
            ("market", market, "="), ("symbol", str(symbol) if symbol is not None else None, "="),
            ("effective_date", start_date, ">="), ("effective_date", end_date, "<="),
        ):
            if value is not None:
                clauses.append(f"{field}{operator}?")
                params.append(value)
        query = "SELECT * FROM corporate_action_events"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY effective_date, market, symbol, event_id"
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["raw_payload"] = json.loads(item.pop("raw_payload_json"))
            result.append(item)
        return result

    def coverage(self):
        query = """SELECT market, COUNT(*) AS event_count,
                   COUNT(DISTINCT symbol) AS symbol_count,
                   MIN(effective_date) AS first_effective_date,
                   MAX(effective_date) AS last_effective_date
                   FROM corporate_action_events GROUP BY market ORDER BY market"""
        with self._connect() as connection:
            return [dict(row) for row in connection.execute(query).fetchall()]
