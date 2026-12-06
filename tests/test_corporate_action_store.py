import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_store import CorporateActionStore


def event(**overrides):
    value = {
        "market": "TWSE", "symbol": "2330", "effective_date": "2026-07-01",
        "event_type": "ex_right_dividend", "event_kind": "息",
        "cash_dividend": 5.0, "stock_dividend_ratio": 0.0,
        "cash_increase_price": 0.0, "cash_increase_ratio": 0.0,
        "previous_close": 1000.0, "reference_price": 995.0,
        "adjustment_factor": 0.995,
        "source_endpoint": "https://www.twse.com.tw/rwd/zh/exRight/TWT49U",
        "source_record_type": "official_daily_result",
    }
    value.update(overrides)
    return value


class CorporateActionStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = CorporateActionStore(os.path.join(self.temp.name, "actions.sqlite"))

    def tearDown(self):
        self.temp.cleanup()

    def test_insert_is_idempotent_and_raw_payload_is_preserved(self):
        item = {"event": event(), "raw_payload": {"股票代號": "2330", "參考價": "995.00"}}
        first = self.store.insert_events([item])
        again = self.store.insert_events([item])
        self.assertEqual(first, {"processed": 1, "inserted": 1, "duplicates": 0})
        self.assertEqual(again, {"processed": 1, "inserted": 0, "duplicates": 1})
        saved = self.store.get_events(market="TWSE", symbol="2330")
        self.assertEqual(saved[0]["raw_payload"], item["raw_payload"])
        self.assertEqual(saved[0]["adjustment_factor"], 0.995)

    def test_same_code_on_different_markets_remains_separate(self):
        twse = {"event": event(), "raw_payload": {"id": "twse"}}
        tpex = {"event": event(market="TPEx"), "raw_payload": {"id": "tpex"}}
        self.store.insert_events([twse, tpex])
        self.assertEqual(len(self.store.get_events(market="TWSE", symbol="2330")), 1)
        self.assertEqual(len(self.store.get_events(market="TPEx", symbol="2330")), 1)

    def test_distinct_raw_source_versions_are_both_retained(self):
        first = {"event": event(), "raw_payload": {"reference": "995.00"}}
        revised = {"event": event(), "raw_payload": {"reference": "994.95"}}
        self.store.insert_events([first, revised])
        self.assertEqual(len(self.store.get_events()), 2)

    def test_missing_reference_prices_are_allowed_for_schedule_events(self):
        scheduled = event(market="TPEx", previous_close=None,
                          reference_price=None, adjustment_factor=None,
                          source_record_type="official_upcoming_schedule")
        self.store.insert_events([{"event": scheduled, "raw_payload": {"schedule": True}}])
        saved = self.store.get_events()[0]
        self.assertIsNone(saved["reference_price"])

    def test_invalid_market_date_and_price_pair_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsupported market"):
            self.store.insert_events([{"event": event(market="OTC"), "raw_payload": {}}])
        with self.assertRaisesRegex(ValueError, "real ISO"):
            self.store.insert_events([{"event": event(effective_date="2026-02-30"), "raw_payload": {}}])
        with self.assertRaisesRegex(ValueError, "both present or both absent"):
            self.store.insert_events([{"event": event(reference_price=None), "raw_payload": {}}])
        self.assertEqual(self.store.coverage(), [])


    def test_par_value_change_event_is_accepted_and_preserved(self):
        item = {"event": event(event_type="par_value_change", market="TPEx",
                               previous_close=491.0, reference_price=49.1,
                               adjustment_factor=0.1),
                "raw_payload": {"證券代號": "6763", "恢復買賣開始參考價": "49.10"}}
        self.store.insert_events([item])
        saved = self.store.get_events(market="TPEx", symbol="2330")
        self.assertEqual(saved[0]["event_type"], "par_value_change")

    def test_coverage_is_market_specific(self):
        self.store.insert_events([
            {"event": event(), "raw_payload": {"id": 1}},
            {"event": event(market="TPEx", symbol="3105"), "raw_payload": {"id": 2}},
        ])
        self.assertEqual([row["market"] for row in self.store.coverage()], ["TPEx", "TWSE"])


if __name__ == "__main__":
    unittest.main()
