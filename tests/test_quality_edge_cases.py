import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.quality import validate_daily_rows


def row(symbol, **updates):
    item = {"symbol": symbol, "open": 10, "high": 11, "low": 9,
            "close": 10.5, "volume": 1000}
    item.update(updates)
    return item


class QualityEdgeCaseTests(unittest.TestCase):
    def test_non_finite_ohlcv_is_excluded(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            result = validate_daily_rows([row("2330", close=bad)], "TWSE")
            self.assertEqual(len(result.accepted), 0)
            self.assertEqual(result.ignored_count, 1)
            self.assertEqual(result.excluded[0].reason, "missing_or_non_numeric_ohlcv")

    def test_bad_row_does_not_stop_valid_rows(self):
        result = validate_daily_rows([
            row("2330", close=float("nan")),
            row("2317")
        ], "TWSE")
        self.assertEqual([r["symbol"] for r in result.accepted], ["2317"])
        self.assertEqual(result.ignored_count, 1)

    def test_valid_numeric_strings_are_normalized(self):
        result = validate_daily_rows([row("2454", close="10.5", volume="1,000")], "TPEx")
        self.assertEqual(result.accepted[0]["close"], 10.5)
        self.assertEqual(result.accepted[0]["volume"], 1000.0)


if __name__ == "__main__":
    unittest.main()
