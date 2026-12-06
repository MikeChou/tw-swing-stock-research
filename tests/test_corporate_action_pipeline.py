import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_pipeline import (hydrate_tpex_scheduled_events, persist_parsed_events, build_official_adjusted_history)


class FakePriceStore:
    def __init__(self, rows):
        self.rows = rows

    def get_history(self, market, symbol, end_date=None):
        return [row for row in self.rows if row["market"] == market
                and row["symbol"] == symbol and row["trade_date"] <= end_date]


class FakeActionStore:
    def __init__(self, records=None):
        self.items = None
        self.records = records or []

    def insert_events(self, items):
        self.items = items
        return {"processed": len(items)}

    def get_events(self, market=None, symbol=None):
        return [row for row in self.records if row["market"] == market and row["symbol"] == symbol]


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


    def test_adjusted_history_uses_official_results_and_excludes_schedule(self):
        records = [
            {"market": "TWSE", "symbol": "2330", "effective_date": "2026-07-01",
             "event_type": "ex_right_dividend", "source_record_type": "official_daily_result",
             "previous_close": 1000.0, "reference_price": 995.0},
            {"market": "TWSE", "symbol": "2330", "effective_date": "2026-08-01",
             "event_type": "ex_right_dividend", "source_record_type": "official_upcoming_schedule",
             "previous_close": None, "reference_price": None},
        ]
        prices = [{"trade_date": "2026-06-30", "close": 1000.0},
                  {"trade_date": "2026-07-01", "close": 995.0}]
        adjusted = build_official_adjusted_history(prices, FakeActionStore(records), "TWSE", "2330")
        self.assertAlmostEqual(adjusted[0]["adjusted_close"], 995.0)
        self.assertEqual(adjusted[1]["adjusted_close"], 995.0)
        self.assertEqual(adjusted[0]["excluded_schedule_event_count"], 1)
        self.assertEqual(adjusted[0]["event_history_completeness"], "not_certified")

    def test_adjusted_history_blocks_when_only_schedule_records_exist(self):
        record = {"market": "TPEx", "symbol": "3105", "event_type": "ex_right_dividend",
                  "source_record_type": "official_upcoming_schedule", "previous_close": None,
                  "reference_price": None}
        with self.assertRaisesRegex(ValueError, "no verified official-result"):
            build_official_adjusted_history([{"trade_date": "2026-06-30", "close": 100.0}],
                                            FakeActionStore([record]), "TPEx", "3105")

    def test_persist_requires_raw_source_evidence(self):
        store = FakeActionStore()
        event = {"market": "TWSE", "raw_source_record": {"股票代號": "2330"}}
        self.assertEqual(persist_parsed_events(store, [event]), {"processed": 1})
        self.assertEqual(store.items[0]["raw_payload"], {"股票代號": "2330"})
        with self.assertRaisesRegex(ValueError, "raw_source_record"):
            persist_parsed_events(store, [{"market": "TPEx"}])


if __name__ == "__main__":
    unittest.main()
