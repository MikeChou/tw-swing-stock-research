import os, sys, unittest
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.relative_strength import calculate_relative_strength

def rows(growth=.01, count=61):
    return [{"trade_date": (date(2026, 1, 1) + timedelta(days=i)).isoformat(), "adjusted_close": 100 * (1+growth)**i,
             "price_adjustment": "adjusted"} for i in range(count)]

class RelativeStrengthTests(unittest.TestCase):
    def test_calculates_20_and_60_session_returns(self):
        result = calculate_relative_strength(rows(.02), rows(.01))
        self.assertEqual(result["observations"], 61)
        self.assertAlmostEqual(result["return_20"], 1.02**20 - 1)
        self.assertAlmostEqual(result["return_60"], 1.02**60 - 1)
        self.assertGreater(result["relative_20"], 0)
    def test_requires_adjusted_prices_and_61_sessions(self):
        with self.assertRaisesRegex(ValueError, "at least 61"):
            calculate_relative_strength(rows(count=60), rows(count=60))
        raw = rows(); raw[0]["price_adjustment"] = "unadjusted"
        with self.assertRaisesRegex(ValueError, "non-adjusted"):
            calculate_relative_strength(raw, rows())
    def test_requires_61_common_sessions(self):
        benchmark = rows()
        benchmark[0]["trade_date"] = "2025-12-31"
        with self.assertRaisesRegex(ValueError, "overlap requires 61"):
            calculate_relative_strength(rows(), benchmark)
    def test_peer_percentile_omits_invalid_and_short_peers(self):
        short = rows(count=30); raw = rows(); raw[0]["price_adjustment"] = "unadjusted"
        result = calculate_relative_strength(rows(.02), rows(.01),
                    {"better": rows(.03), "weaker": rows(.005), "short": short, "raw": raw})
        self.assertEqual(result["peer_count_20"], 2)
        self.assertEqual(result["peer_percentile_20"], 50.0)
    def test_duplicate_dates_rejected(self):
        stock = rows(); stock[-1]["trade_date"] = stock[-2]["trade_date"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            calculate_relative_strength(stock, rows())

if __name__ == "__main__": unittest.main()