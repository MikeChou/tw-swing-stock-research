import os
import sys
import json
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from unittest.mock import patch

from tw_swing.supabase_store import SupabaseRestStore, SupabaseWriteError


class FakeResponse:
    status = 201
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return b""


class SupabaseRestStoreTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def opener(request, timeout):
            self.calls.append((request, timeout))
            return FakeResponse()
        self.store = SupabaseRestStore(
            "https://example.supabase.co", "sb_secret_test",
            opener=opener, sleeper=lambda _: None,
        )

    def test_upsert_batches_and_uses_conflict_key(self):
        rows = [{"market": "TWSE", "symbol": str(i), "trade_date": "2026-12-04"} for i in range(3)]
        result = self.store.upsert("daily_prices", rows, batch_size=2)
        self.assertEqual(result, {"processed": 3, "batches": 2})
        request = self.calls[0][0]
        self.assertIn("on_conflict=market%2Csymbol%2Ctrade_date", request.full_url)
        self.assertEqual(request.get_header("Prefer"), "resolution=merge-duplicates,return=minimal")
        self.assertEqual(json.loads(request.data), rows[:2])

    def test_append_only_uses_ignore_duplicates(self):
        row = {"record_id": "abc", "market": "TWSE"}
        self.store.insert_append_only("index_history_records", [row])
        self.assertEqual(self.calls[0][0].get_header("Prefer"), "resolution=ignore-duplicates,return=minimal")

    def test_stock_master_history_is_append_only(self):
        row = {"history_id": "h1", "market": "TWSE", "symbol": "2330"}
        self.store.insert_append_only("stock_master_history", [row])
        request = self.calls[0][0]
        self.assertIn("on_conflict=history_id", request.full_url)
        self.assertEqual(request.get_header("Prefer"), "resolution=ignore-duplicates,return=minimal")

    def test_rejects_unknown_table_and_inconsistent_columns(self):
        with self.assertRaisesRegex(ValueError, "not enabled"):
            self.store.upsert("users", [{"id": 1}])
        with self.assertRaisesRegex(ValueError, "identical columns"):
            self.store.upsert("daily_prices", [{"market": "TWSE"}, {"symbol": "2330"}])

    def test_rejects_non_https_url(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            SupabaseRestStore("http://example.com", "secret")

    def test_from_env_requires_credentials(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "SUPABASE_URL"):
                SupabaseRestStore.from_env()


if __name__ == "__main__":
    unittest.main()
