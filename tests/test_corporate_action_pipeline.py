import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_pipeline import hydrate_tpex_scheduled_events, persist_parsed_events


class FakePriceStore:
    def __init__(self, rows):
        self.rows = rows

    def get_history(self, market, symbol, end_date=None):
        return [row for row in self.rows if row["market"] == market
                and row["symbol"] == symbol and row["trade_date"] <= end_date]


class FakeActionStore:
    def __init__(self):
        self.items = None

    def insert_events(self, items):
        self.items = items
        return {"processed": len(items)}


class CorporateActionPipelineTests(unittest.TestCase):
    def test_tpex_schedule_hydrates_from_last_pre_event_close(self):
        source = {
            "market": "TPEx", "symbol": "3105", "effective_date": "2026-12-04",
            "cash_dividend": 2.0, "stock_dividend_ratio": 0.0,
            "cash_increase_price": 0.0, "cash_increase_ratio": 0.0,
            "previous_close": None, "reference_price": None,
        }
        prices = FakePriceStore([
            {"market": "TPEx", "symbol": "3105", "trade_date": "2026-12-02", "close": 100.0},
            {"market": "TPEx", "symbol": "3105", "trade_date": "2026-12-03", "close": 101.0},
            {"market": "TPEx", "symbol": "3105", "trade_date": "2026-12-04", "close": 99.0},
        ])
        result = hydrate_tpex_scheduled_events([source], prices)[0]
        self.assertEqual(result["previous_close"], 101.0)
        self.assertEqual(result["previous_close_date"], "2026-12-03")
        self.assertEqual(result["reference_price"], 99.0)
        self.assertAlmostEqual(result["adjustment_factor"], 99.0 / 101.0)
        self.assertEqual(result["resolution_status"], "theoretical_pending_official_crosscheck")

    def test_missing_prior_price_is_blocked_not_zero_filled(self):
        source = {"market": "TPEx", "symbol": "3105", "effective_date": "2026-12-04",
                  "previous_close": None, "reference_price": None}
        result = hydrate_tpex_scheduled_events([source], FakePriceStore([]))[0]
        self.assertEqual(result["resolution_status"], "blocked_missing_previous_close")
        self.assertIsNone(result.get("adjustment_factor"))

    def test_persist_requires_raw_source_evidence(self):
        store = FakeActionStore()
        event = {"market": "TWSE", "raw_source_record": {"股票代號": "2330"}}
        self.assertEqual(persist_parsed_events(store, [event]), {"processed": 1})
        self.assertEqual(store.items[0]["raw_payload"], {"股票代號": "2330"})
        with self.assertRaisesRegex(ValueError, "raw_source_record"):
            persist_parsed_events(store, [{"market": "TPEx"}])


if __name__ == "__main__":
    unittest.main()
