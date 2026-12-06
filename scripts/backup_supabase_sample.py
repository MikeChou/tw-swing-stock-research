"""Export private Supabase research tables and verify a local SQLite restore.

The workflow artifact is short-term evidence, not a permanent backup destination.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TABLES = ("stock_master", "daily_prices", "index_history_records")
PAGE_SIZE = 1000


def canonical(row: dict) -> bytes:
    return json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fetch_table(base_url: str, key: str, table: str) -> list[dict]:
    rows: list[dict] = []
    offset = 0
    while True:
        query = urlencode({"select": "*", "order": "1", "limit": str(PAGE_SIZE)})
        url = f"{base_url.rstrip('/')}/rest/v1/{table}?{query}"
        request = Request(url, headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Range": f"{offset}-{offset + PAGE_SIZE - 1}",
        })
        with urlopen(request, timeout=60) as response:
            page = json.loads(response.read().decode("utf-8"))
        if not isinstance(page, list):
            raise RuntimeError(f"unexpected response shape for {table}")
        rows.extend(page)
        if len(page) < PAGE_SIZE:
            break
        offset += PAGE_SIZE
    return rows


def digest(rows: list[dict]) -> str:
    h = hashlib.sha256()
    for row in sorted(rows, key=canonical):
        h.update(canonical(row))
        h.update(b"\n")
    return h.hexdigest()


def main() -> int:
    base_url = os.environ["SUPABASE_URL"].strip()
    key = (os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    if not base_url.startswith("https://") or not key:
        raise RuntimeError("valid SUPABASE_URL and server-side secret key are required")

    out = Path("artifacts/supabase_backup")
    out.mkdir(parents=True, exist_ok=True)
    db_path = out / "research_backup.sqlite"
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "project_scope": "bounded sample: TWSE 2330, TPEx 3105 and verified benchmark sample",
        "tables": {},
        "restore_verification": {},
    }
    with sqlite3.connect(db_path) as db:
        db.execute("create table if not exists backup_rows (table_name text not null, row_json text not null)")
        db.execute("delete from backup_rows")
        for table in TABLES:
            rows = fetch_table(base_url, key, table)
            if not rows:
                raise RuntimeError(f"backup table unexpectedly empty: {table}")
            for row in rows:
                db.execute("insert into backup_rows values (?,?)", (table, canonical(row).decode("utf-8")))
            manifest["tables"][table] = {"rows": len(rows), "sha256": digest(rows)}
        db.commit()

    # Restore drill: read the backup into a fresh in-memory SQLite DB and compare row counts and hashes.
    with sqlite3.connect(db_path) as source, sqlite3.connect(":memory:") as restored:
        restored.execute("create table backup_rows (table_name text not null, row_json text not null)")
        restored.executemany("insert into backup_rows values (?,?)", source.execute("select table_name,row_json from backup_rows"))
        for table in TABLES:
            source_rows = [json.loads(x[0]) for x in source.execute("select row_json from backup_rows where table_name=?", (table,))]
            restored_rows = [json.loads(x[0]) for x in restored.execute("select row_json from backup_rows where table_name=?", (table,))]
            expected = manifest["tables"][table]
            actual_hash = digest(restored_rows)
            if len(restored_rows) != expected["rows"] or actual_hash != expected["sha256"]:
                raise RuntimeError(f"restore verification failed for {table}")
            manifest["restore_verification"][table] = {
                "restored_rows": len(restored_rows),
                "sha256_matches": actual_hash == expected["sha256"],
                "status": "passed",
            }

    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
