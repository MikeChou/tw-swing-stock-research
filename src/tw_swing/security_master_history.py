"""Point-in-time security-master evidence normalization.

A current snapshot is observation evidence only. It is never backdated into
historical validity intervals without an authoritative effective date.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from typing import Iterable


def parse_roc_date(value: str | None) -> date | None:
    """Parse ROC dates as YYYMMDD, YYMMDD, or Gregorian YYYYMMDD."""
    if value is None:
        return None
    raw = str(value).strip().replace("/", "").replace("-", "")
    if not raw:
        return None
    if not raw.isdigit():
        raise ValueError(f"unsupported ROC date: {value}")
    if len(raw) == 8:
        return date(int(raw[:4]), int(raw[4:6]), int(raw[6:8]))
    if len(raw) == 7:
        return date(int(raw[:3]) + 1911, int(raw[3:5]), int(raw[5:7]))
    if len(raw) == 6:
        return date(int(raw[:2]) + 1911, int(raw[2:4]), int(raw[4:6]))
    raise ValueError(f"unsupported ROC date: {value}")


def build_observation_records(
    rows: Iterable[dict],
    *,
    observed_at: str | None = None,
) -> list[dict]:
    """Create immutable snapshot evidence; no inferred valid_from/valid_to."""
    stamp = observed_at or datetime.now(timezone.utc).isoformat()
    records = []
    for row in rows:
        market, symbol = row.get("market"), str(row.get("symbol", "")).strip()
        if market not in ("TWSE", "TPEx") or not symbol:
            raise ValueError("each record requires a supported market and symbol")
        raw = row.get("raw_payload") or {
            key: row.get(key) for key in (
                "market", "symbol", "name", "company_name", "industry_code",
                "source_industry_code", "instrument_type", "listing_status",
                "listing_date", "source_report_date", "source_endpoint",
            )
        }
        payload = json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        report_date = parse_roc_date(row.get("source_report_date"))
        listing_date = parse_roc_date(row.get("listing_date"))
        history_id = hashlib.sha256(
            f"{market}|{symbol}|{stamp}|{digest}".encode("utf-8")
        ).hexdigest()
        records.append({
            "history_id": history_id,
            "market": market,
            "symbol": symbol,
            "company_name": row.get("company_name"),
            "short_name": row.get("name"),
            "instrument_type": row.get("instrument_type") or "unclassified",
            "listing_status": row.get("listing_status") or "present_in_current_official_master",
            "listing_date": listing_date.isoformat() if listing_date else None,
            "delisting_date": None,
            "industry_code": row.get("industry_code"),
            "industry_name": row.get("industry_name"),
            "industry_dictionary_version": row.get("industry_dictionary_version"),
            "valid_from": None,
            "valid_to": None,
            "effective_date_basis": "observation_only",
            "source_report_date": report_date.isoformat() if report_date else None,
            "observed_at": stamp,
            "source_endpoint": row.get("source_endpoint") or "unknown",
            "source_payload_sha256": digest,
            "raw_payload": raw,
        })
    return records


def point_in_time_record(records: Iterable[dict], market: str, symbol: str, as_of: str) -> dict | None:
    """Return a unique verified interval record; ignore observation-only snapshots."""
    target = date.fromisoformat(as_of)
    matches = []
    for row in records:
        if row.get("market") != market or str(row.get("symbol")) != str(symbol):
            continue
        if row.get("effective_date_basis") not in (
            "official_effective_date", "listing_date", "delisting_date"
        ):
            continue
        start = row.get("valid_from")
        end = row.get("valid_to")
        if not start or date.fromisoformat(start) > target:
            continue
        if end and target >= date.fromisoformat(end):
            continue
        matches.append(row)
    if len(matches) > 1:
        raise ValueError("overlapping verified point-in-time intervals")
    return matches[0] if matches else None



def build_official_industry_change_record(
    *,
    market: str,
    symbol: str,
    company_name: str,
    old_industry_code: str,
    old_industry_name: str,
    new_industry_code: str,
    new_industry_name: str,
    effective_date: str,
    observed_at: str,
    source_endpoint: str,
    raw_payload: dict,
) -> dict:
    """Normalize an explicitly announced industry change using its effective date."""
    if market not in ("TWSE", "TPEx") or not symbol:
        raise ValueError("industry change requires supported market and symbol")
    start = date.fromisoformat(effective_date)
    if old_industry_code == new_industry_code and old_industry_name == new_industry_name:
        raise ValueError("industry change must change the classification")
    payload = json.dumps(raw_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    history_id = hashlib.sha256(
        f"{market}|{symbol}|{start.isoformat()}|{digest}".encode("utf-8")
    ).hexdigest()
    return {
        "history_id": history_id,
        "market": market,
        "symbol": symbol,
        "company_name": company_name,
        "short_name": None,
        "instrument_type": "ordinary_share",
        "listing_status": "listed_or_otc_as_of_effective_date",
        "listing_date": None,
        "delisting_date": None,
        "industry_code": new_industry_code,
        "industry_name": new_industry_name,
        "industry_dictionary_version": None,
        "valid_from": start.isoformat(),
        "valid_to": None,
        "effective_date_basis": "official_effective_date",
        "source_report_date": None,
        "observed_at": observed_at,
        "source_endpoint": source_endpoint,
        "source_payload_sha256": digest,
        "raw_payload": {
            "announcement": raw_payload,
            "previous_industry_code": old_industry_code,
            "previous_industry_name": old_industry_name,
            "new_industry_code": new_industry_code,
            "new_industry_name": new_industry_name,
        },
    }
