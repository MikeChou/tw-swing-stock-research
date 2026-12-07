"""Read-only Supabase source readiness probe for S0.

This probe intentionally does not build candidate scores. It reports whether
required source datasets are available and sufficiently populated. Missing
sources remain blockers; no synthetic values or zero-filling is permitted.
"""
from __future__ import annotations

import os
import urllib.error
import urllib.request
from typing import Any


REQUIRED_TABLES = (
    "stock_master",
    "daily_prices",
    "institutional_flows",
    "monthly_revenue",
    "valuation_snapshots",
    "industry_strength_snapshots",
)


class SourceConfigurationError(RuntimeError):
    pass


def _config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    if not url or not key:
        raise SourceConfigurationError("supabase_preview_environment_not_configured")
    return url, key


def _count_table(base_url: str, key: str, table: str) -> int:
    request = urllib.request.Request(
        f"{base_url}/rest/v1/{table}?select=*",
        method="HEAD",
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Prefer": "count=exact",
            "Range": "0-0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            content_range = response.headers.get("Content-Range", "")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return -1
        raise RuntimeError(f"supabase_source_probe_http_{exc.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("supabase_source_probe_unavailable") from None
    if "/" not in content_range:
        return -2
    try:
        return int(content_range.rsplit("/", 1)[1])
    except ValueError:
        return -2


def inspect_source_readiness() -> dict[str, Any]:
    base_url, key = _config()
    counts: dict[str, int] = {}
    for table in REQUIRED_TABLES:
        counts[table] = _count_table(base_url, key, table)

    missing_tables = [name for name, count in counts.items() if count == -1]
    unknown_counts = [name for name, count in counts.items() if count == -2]
    empty_tables = [name for name, count in counts.items() if count == 0]
    blockers = []
    if missing_tables:
        blockers.append({"code": "required_source_table_missing", "tables": missing_tables})
    if unknown_counts:
        blockers.append({"code": "source_row_count_unavailable", "tables": unknown_counts})
    if empty_tables:
        blockers.append({"code": "required_source_table_empty", "tables": empty_tables})
    if counts.get("stock_master", 0) > 0 and counts.get("daily_prices", 0) > 0:
        # A non-empty table is not proof of market-wide coverage or valid PIT fields.
        blockers.append({
            "code": "point_in_time_and_market_coverage_not_yet_certified",
            "tables": ["stock_master", "daily_prices", "institutional_flows"],
        })
    return {
        "status": "ready_for_source_assembly" if not blockers else "source_incomplete",
        "source_counts": counts,
        "blockers": blockers,
        "scoring_enabled": False,
        "policy": "missing_or_uncertified_data_is_excluded_not_zero_filled",
    }
