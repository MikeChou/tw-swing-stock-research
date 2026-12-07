"""Minimal, idempotent Supabase PostgREST writer for server-side ingestion.

Credentials are read only from environment variables. Never expose the secret
key to browser code, logs, reports, or committed files.
"""
from __future__ import annotations

import json
import os
import time
from typing import Callable, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


UPSERT_TABLES = {
    "stock_master": "market,symbol",
    "daily_prices": "market,symbol,trade_date",
    "adjusted_daily_prices": "market,symbol,trade_date,adjustment_basis_date,adjustment_method_version",
    "monthly_revenue": "market,symbol,revenue_month,captured_at",
    "data_ingestion_runs": "run_id",
}
APPEND_ONLY_TABLES = {
    "institutional_flows": "market,symbol,trade_date,captured_at",
    "corporate_action_events": "event_id",
    "index_history_records": "record_id",
    "stock_master_history": "history_id",
}


class SupabaseWriteError(RuntimeError):
    """A sanitized PostgREST write failure."""


class SupabaseRestStore:
    def __init__(
        self,
        url: str,
        secret_key: str,
        *,
        timeout: float = 30,
        retries: int = 3,
        opener: Callable = urlopen,
        sleeper: Callable = time.sleep,
    ):
        self.url = url.rstrip("/")
        self.secret_key = secret_key
        self.timeout = timeout
        self.retries = retries
        self.opener = opener
        self.sleeper = sleeper
        if not self.url.startswith("https://"):
            raise ValueError("SUPABASE_URL must be an HTTPS URL")
        if not self.secret_key.strip():
            raise ValueError("Supabase secret key is required")

    @classmethod
    def from_env(cls):
        url = os.environ.get("SUPABASE_URL", "").strip()
        key = (os.environ.get("SUPABASE_SECRET_KEY")
               or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
        if not url or not key:
            raise RuntimeError(
                "Set SUPABASE_URL and SUPABASE_SECRET_KEY "
                "(or legacy SUPABASE_SERVICE_ROLE_KEY) in the server environment"
            )
        return cls(url, key)

    def _write(self, table: str, rows: list[dict], conflict: str, *, ignore_duplicates: bool):
        query = urlencode({"on_conflict": conflict})
        url = f"{self.url}/rest/v1/{table}?{query}"
        resolution = "ignore-duplicates" if ignore_duplicates else "merge-duplicates"
        body = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        request = Request(
            url,
            data=body,
            method="POST",
            headers={
                "apikey": self.secret_key,
                "Authorization": f"Bearer {self.secret_key}",
                "Content-Type": "application/json",
                "Prefer": f"resolution={resolution},return=minimal",
            },
        )
        for attempt in range(self.retries + 1):
            try:
                response = self.opener(request, timeout=self.timeout)
                with response:
                    status = getattr(response, "status", 200)
                    response.read()
                if status < 200 or status >= 300:
                    raise SupabaseWriteError(f"Supabase write returned HTTP {status}")
                return len(rows)
            except HTTPError as exc:
                # Retry only throttling and server-side transient failures.
                if exc.code not in (429, 500, 502, 503, 504) or attempt >= self.retries:
                    # Surface only PostgreSQL's code and short message. Never log request
                    # headers, credentials, or the submitted row payload.
                    try:
                        error_body = json.loads(exc.read().decode("utf-8", errors="replace"))
                        pg_code = str(error_body.get("code") or "")
                        message = str(error_body.get("message") or "")
                    except Exception:
                        pg_code, message = "", ""
                    diagnostic = f" ({pg_code}) {message[:240]}" if (pg_code or message) else ""
                    raise SupabaseWriteError(
                        f"Supabase rejected write with HTTP {exc.code}{diagnostic}"
                    ) from None
            except (URLError, TimeoutError, OSError) as exc:
                if attempt >= self.retries:
                    raise SupabaseWriteError(
                        f"Supabase connection failed after {attempt + 1} attempts"
                    ) from None
            self.sleeper(min(2 ** attempt, 8))
        raise SupabaseWriteError("Supabase write failed")

    def _write_many(self, table: str, rows: Iterable[dict], *, append_only: bool, batch_size: int):
        allowed = APPEND_ONLY_TABLES if append_only else UPSERT_TABLES
        if table not in allowed:
            raise ValueError(f"table is not enabled for this writer: {table}")
        if not isinstance(batch_size, int) or isinstance(batch_size, bool) or not 1 <= batch_size <= 500:
            raise ValueError("batch_size must be between 1 and 500")
        materialized = list(rows)
        if not materialized:
            return {"processed": 0, "batches": 0}
        if any(not isinstance(row, dict) or not row for row in materialized):
            raise ValueError("every row must be a non-empty object")
        expected = set(materialized[0])
        if any(set(row) != expected for row in materialized):
            raise ValueError("all rows in a batch must have identical columns")
        written = 0
        batches = 0
        for offset in range(0, len(materialized), batch_size):
            chunk = materialized[offset:offset + batch_size]
            written += self._write(
                table, chunk, allowed[table], ignore_duplicates=append_only
            )
            batches += 1
        return {"processed": written, "batches": batches}

    def upsert(self, table: str, rows: Iterable[dict], batch_size: int = 500):
        return self._write_many(table, rows, append_only=False, batch_size=batch_size)

    def insert_append_only(self, table: str, rows: Iterable[dict], batch_size: int = 500):
        return self._write_many(table, rows, append_only=True, batch_size=batch_size)
