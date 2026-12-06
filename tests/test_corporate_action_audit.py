import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_audit import iter_months, collect_monthly_prices, audit_official_events, retry_transient


class CorporateActionAuditTests(unittest.TestCase):
    def test_retry_transient_recovers_after_temporary_network_failure(self):
        calls = {"count": 0}
        def operation():
            calls["count"] += 1
            if calls["count"] < 3:
                raise TimeoutError("temporary network timeout")
            return "ok"
        self.assertEqual(retry_transient(operation, attempts=3, sleep=lambda _: None), "ok")
        self.assertEqual(calls["count"], 3)

    def test_retry_transient_does_not_retry_schema_or_data_errors(self):
        calls = {"count": 0}
        def operation():
            calls["count"] += 1
            raise ValueError("schema drift")
        with self.assertRaisesRegex(ValueError, "schema drift"):
            retry_transient(operation, attempts=3, sleep=lambda _: None)
        self.assertEqual(calls["count"], 1)
    def test_iter_months_crosses_year_boundary(self):
        self.assertEqual(iter_months("2023-11", "2024-02"),
                         ["2023-11", "2023-12", "2024-01", "2024-02"])

    def test_iter_months_rejects_invalid_or_reversed_ranges(self):
        for args in (("2024-13", "2025-01"), ("2024-02", "2024-01"), ("2024/01", "2024-02")):
            with self.assertRaises(ValueError):
                iter_months(*args)

    def test_collect_monthly_prices_requires_complete_months_and_unique_dates(self):
        def fetch(symbol, month):
            return [{"trade_date": month + "-02", "close": 10.0}]
        self.assertEqual(len(collect_monthly_prices(fetch, "2330", "2024-01", "2024-02", 0)), 2)
        with self.assertRaisesRegex(ValueError, "no historical price rows"):
            collect_monthly_prices(lambda s, m: [], "2330", "2024-01", "2024-01", 0)

    def test_audit_checks_each_official_event_against_prior_session(self):
        prices = [{"trade_date": "2024-01-31", "close": 100.0},
                  {"trade_date": "2024-02-01", "close": 98.0}]
        events = [{"market": "TWSE", "symbol": "2330", "effective_date": "2024-02-01",
                   "previous_close": 100.0, "reference_price": 98.0, "event_kind": "息"}]
        result = audit_official_events(events, prices, "2330", "TWSE")
        self.assertEqual(result[0]["previous_trade_date"], "2024-01-31")
        self.assertEqual(result[0]["validation"], "passed")
        self.assertAlmostEqual(result[0]["adjustment_factor"], 0.98)

    def test_different_event_types_on_same_date_are_both_validated(self):
        prices = [{"trade_date": "2024-01-31", "close": 100.0}]
        events = [
            {"market": "TWSE", "symbol": "2330", "effective_date": "2024-02-01",
             "event_type": "ex_right_dividend", "previous_close": 100.0, "reference_price": 99.0},
            {"market": "TWSE", "symbol": "2330", "effective_date": "2024-02-01",
             "event_type": "capital_reduction", "previous_close": 100.0, "reference_price": 101.0},
        ]
        self.assertEqual(len(audit_official_events(events, prices, "2330", "TWSE")), 2)
    def test_audit_fails_closed_on_price_mismatch(self):
        prices = [{"trade_date": "2024-01-31", "close": 99.0}]
        events = [{"market": "TPEx", "symbol": "3105", "effective_date": "2024-02-01",
                   "previous_close": 100.0, "reference_price": 98.0}]
        with self.assertRaisesRegex(ValueError, "previous-close mismatch"):
            audit_official_events(events, prices, "3105", "TPEx")


if __name__ == "__main__":
    unittest.main()
