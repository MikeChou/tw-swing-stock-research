import os, sys, tempfile, unittest
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.historical_store import HistoricalPriceStore
from tw_swing.history_readiness import audit_history_readiness


def row(date, adjustment="unadjusted"):
    return {
        "market": "TWSE", "symbol": "2330", "trade_date": date,
        "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0,
        "volume_shares": 1000.0, "turnover_twd": 100000.0,
        "source_endpoint": "official", "price_adjustment": adjustment,
        "source_period": date[:7],
    }


class HistoryReadinessTests(unittest.TestCase):
    def test_unadjusted_history_is_blocked_even_when_61_days_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoricalPriceStore(os.path.join(directory, "history.sqlite"))
            start = date(2026, 1, 1)
            rows = [row((start + timedelta(days=offset)).isoformat()) for offset in range(61)]
            store.upsert_rows(rows)
            result = audit_history_readiness(store, [{"market": "TWSE", "symbol": "2330"}])
            item = result["items"][0]
            self.assertFalse(item["rs20_rs60_ready"])
            self.assertIn("insufficient_adjusted_prices", item["blockers"])

    def test_adjusted_history_with_minimum_days_is_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoricalPriceStore(os.path.join(directory, "history.sqlite"))
            start = date(2026, 1, 1)
            rows = [row((start + timedelta(days=offset)).isoformat(), "adjusted") for offset in range(61)]
            store.upsert_rows(rows)
            result = audit_history_readiness(store, [{"market": "TWSE", "symbol": "2330"}])
            self.assertTrue(result["items"][0]["rs20_rs60_ready"])

    def test_empty_history_is_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoricalPriceStore(os.path.join(directory, "history.sqlite"))
            result = audit_history_readiness(store, [{"market": "TPEx", "symbol": "3105"}])
            self.assertEqual(result["blocked_count"], 1)
            self.assertIn("insufficient_observations", result["items"][0]["blockers"])


if __name__ == "__main__":
    unittest.main()
