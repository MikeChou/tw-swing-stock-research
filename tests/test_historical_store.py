import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.historical_store import HistoricalPriceStore


def row(**overrides):
    value = {
        "market": "TPEx", "symbol": "3105", "trade_date": "2026-12-01",
        "open": 177.0, "high": 180.5, "low": 174.0, "close": 180.0,
        "volume_shares": 13313000.0, "turnover_twd": 2372399000.0,
        "change": 5.0, "trade_count": 8046, "source_note": "",
        "source_endpoint": "https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock",
        "price_adjustment": "unadjusted", "source_period": "2026-12",
        "source_volume_unit": "lots", "source_turnover_unit": "thousand_twd",
    }
    value.update(overrides)
    return value


class HistoricalPriceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = HistoricalPriceStore(os.path.join(self.temp.name, "prices.sqlite"))

    def tearDown(self):
        self.temp.cleanup()

    def test_insert_is_idempotent_and_uses_market_symbol_date_key(self):
        first = self.store.upsert_rows([row()])
        again = self.store.upsert_rows([row()])
        self.assertEqual(first, {"processed": 1, "inserted": 1, "updated": 0})
        self.assertEqual(again, {"processed": 1, "inserted": 0, "updated": 1})
        self.assertEqual(len(self.store.get_history("TPEx", "3105")), 1)

    def test_twse_and_tpex_same_symbol_date_are_separate(self):
        twse = row(market="TWSE", symbol="2330", trade_date="2026-12-01")
        tpex = row(market="TPEx", symbol="2330", trade_date="2026-12-01")
        self.store.upsert_rows([twse, tpex])
        self.assertEqual(len(self.store.get_history("TWSE", "2330")), 1)
        self.assertEqual(len(self.store.get_history("TPEx", "2330")), 1)

    def test_rejects_non_finite_or_invalid_ohlc_without_zero_filling(self):
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.store.upsert_rows([row(volume_shares=float("nan"))])
        with self.assertRaisesRegex(ValueError, "high is inconsistent"):
            self.store.upsert_rows([row(high=170.0)])
        with self.assertRaisesRegex(ValueError, "real ISO"):
            self.store.upsert_rows([row(trade_date="2026-02-30")])
        self.assertEqual(self.store.coverage(), [])

    def test_rejects_duplicate_keys_in_one_input_batch(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            self.store.upsert_rows([row(), row()])

    def test_history_date_range_and_coverage(self):
        self.store.upsert_rows([
            row(trade_date="2026-12-01"),
            row(trade_date="2026-12-02", source_period="2026-12"),
        ])
        history = self.store.get_history("TPEx", "3105", "2026-12-02", "2026-12-02")
        self.assertEqual([item["trade_date"] for item in history], ["2026-12-02"])
        self.assertEqual(self.store.coverage(), [{
            "market": "TPEx", "row_count": 2, "symbol_count": 1,
            "first_trade_date": "2026-12-01", "last_trade_date": "2026-12-02",
        }])


if __name__ == "__main__":
    unittest.main()
