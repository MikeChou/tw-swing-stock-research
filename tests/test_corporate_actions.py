import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_actions import (
    calculate_ex_right_reference_price,
    calculate_backward_adjustment_factor,
    apply_backward_adjustment,
)


class CorporateActionMathTests(unittest.TestCase):
    def test_cash_dividend_reference_price(self):
        self.assertAlmostEqual(calculate_ex_right_reference_price(100, cash_dividend=5), 95)

    def test_stock_dividend_reference_price(self):
        self.assertAlmostEqual(calculate_ex_right_reference_price(100, stock_dividend_ratio=0.1), 100/1.1)

    def test_cash_dividend_and_stock_dividend(self):
        self.assertAlmostEqual(calculate_ex_right_reference_price(100, 5, 0.1), 95/1.1)

    def test_cash_capital_increase(self):
        # 10% subscription at NT$50, no cash/stock dividend.
        self.assertAlmostEqual(calculate_ex_right_reference_price(
            100, cash_increase_price=50, cash_increase_ratio=0.1), 95.4545454545)

    def test_adjustment_factor(self):
        self.assertAlmostEqual(calculate_backward_adjustment_factor(100, 95), 0.95)

    def test_backward_adjustment_does_not_overwrite_raw_close(self):
        prices = [
            {"trade_date": "2026-06-01", "close": 100.0},
            {"trade_date": "2026-06-02", "close": 96.0},
        ]
        events = [{
            "event_type": "cash_dividend", "effective_date": "2026-06-02",
            "previous_close": 100.0, "reference_price": 95.0,
        }]
        result = apply_backward_adjustment(prices, events)
        self.assertEqual(result[0]["raw_close"], 100.0)
        self.assertAlmostEqual(result[0]["adjusted_close"], 95.0)
        self.assertEqual(result[1]["raw_close"], 96.0)
        self.assertAlmostEqual(result[1]["adjusted_close"], 96.0)
        self.assertEqual(prices[0]["close"], 100.0)

    def test_multiple_events_compound_only_for_pre_event_dates(self):
        prices = [{"trade_date": "2026-01-01", "close": 100.0},
                  {"trade_date": "2026-02-01", "close": 90.0},
                  {"trade_date": "2026-03-01", "close": 85.0}]
        events = [
            {"event_type": "cash_dividend", "effective_date": "2026-02-01",
             "previous_close": 100.0, "reference_price": 95.0},
            {"event_type": "stock_dividend", "effective_date": "2026-03-01",
             "previous_close": 90.0, "reference_price": 90/1.1},
        ]
        result = apply_backward_adjustment(prices, events)
        self.assertAlmostEqual(result[0]["adjusted_close"], 100*0.95*(1/1.1))
        self.assertAlmostEqual(result[1]["adjusted_close"], 90/1.1)
        self.assertAlmostEqual(result[2]["adjusted_close"], 85)


    def test_capital_reduction_reference_factor_adjusts_prior_prices(self):
        prices = [{"trade_date": "2023-07-07", "close": 17.80},
                  {"trade_date": "2023-07-10", "close": 66.63}]
        events = [{
            "event_type": "capital_reduction", "effective_date": "2023-07-10",
            "previous_close": 17.80, "reference_price": 66.63,
        }]
        result = apply_backward_adjustment(prices, events)
        self.assertAlmostEqual(result[0]["adjustment_factor"], 66.63 / 17.80)
        self.assertAlmostEqual(result[0]["adjusted_close"], 66.63)
        self.assertEqual(result[1]["adjusted_close"], 66.63)


    def test_par_value_change_factor_adjusts_pre_change_prices(self):
        prices = [{"trade_date": "2024-09-06", "close": 491.0},
                  {"trade_date": "2024-09-09", "close": 49.1}]
        events = [{
            "event_type": "par_value_change", "effective_date": "2024-09-09",
            "previous_close": 491.0, "reference_price": 49.1,
        }]
        result = apply_backward_adjustment(prices, events)
        self.assertAlmostEqual(result[0]["adjustment_factor"], 0.1)
        self.assertAlmostEqual(result[0]["adjusted_close"], 49.1)
        self.assertEqual(result[1]["adjusted_close"], 49.1)

    def test_unsupported_event_blocks_adjustment(self):
        with self.assertRaisesRegex(ValueError, "unsupported corporate action"):
            apply_backward_adjustment([{"trade_date": "2026-01-01", "close": 10}],
                [{"event_type": "stock_split", "effective_date": "2026-02-01",
                  "previous_close": 10, "reference_price": 5}])

    def test_invalid_values_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "cash_dividend cannot exceed"):
            calculate_ex_right_reference_price(10, cash_dividend=11)
        with self.assertRaisesRegex(ValueError, "finite and non-negative"):
            calculate_ex_right_reference_price(100, stock_dividend_ratio=float("nan"))


if __name__ == "__main__":
    unittest.main()
