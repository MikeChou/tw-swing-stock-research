import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.quality import validate_daily_rows
from tw_swing.indicators import sma, rsi, macd
from tw_swing.sources import roc_date_to_iso, normalize_twse_quote
from tw_swing.scoring import score_stock


class QualityTests(unittest.TestCase):
    def test_bad_row_excluded_without_stopping_batch(self):
        rows = [
            {"symbol": "2330", "open": "900", "high": "910", "low": "890", "close": "905", "volume": "1000"},
            {"symbol": "1234", "open": "", "high": "10", "low": "9", "close": "9.5", "volume": "100"},
        ]
        result = validate_daily_rows(rows, "TWSE")
        self.assertEqual(len(result.accepted), 1)
        self.assertEqual(result.ignored_count, 1)
        self.assertEqual(result.excluded[0].reason, "missing_or_non_numeric_ohlcv")

    def test_ohlc_invalid(self):
        row = {"symbol": "1111", "open": 10, "high": 9, "low": 8, "close": 8.5, "volume": 10}
        self.assertEqual(validate_daily_rows([row], "TPEx").ignored_count, 1)


class IndicatorTests(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(sma([1, 2, 3, 4], 3), 3)

    def test_rsi_uptrend(self):
        self.assertEqual(rsi(list(range(1, 20))), 100)

    def test_macd_exists(self):
        self.assertIsNotNone(macd([float(x) for x in range(1, 70)]))


class SourceTests(unittest.TestCase):
    def test_roc_date(self):
        self.assertEqual(roc_date_to_iso("1151204"), "2026-12-04")

    def test_twse_normalize(self):
        normalized = normalize_twse_quote({
            "Code": "2330", "Name": "台積電", "Date": "1151204",
            "OpeningPrice": "1000", "HighestPrice": "1010", "LowestPrice": "990",
            "ClosingPrice": "1005", "TradeVolume": "123"
        })
        self.assertEqual(normalized["trade_date"], "2026-12-04")
        self.assertEqual(normalized["symbol"], "2330")


class ScoringTests(unittest.TestCase):
    def test_score_is_bounded(self):
        closes = [100 + i * 0.5 for i in range(80)]
        volumes = [10000 + i * 10 for i in range(80)]
        score = score_stock(
            closes, volumes, sector_rs20=.04, revenue_yoy=.2, revenue_3m_trend=.1,
            foreign_net_5=100, trust_net_5=20, dealer_net_5=5,
            foreign_net_20=200, trust_net_20=50, dealer_net_20=10,
            pe=20, eps=10, sector_breadth=.65
        )
        self.assertGreaterEqual(score.total, 0)
        self.assertLessEqual(score.total, 100)
        self.assertAlmostEqual(score.total, score.sector + score.fundamental + score.flow +
                               score.technical + score.risk, places=1)


if __name__ == "__main__":
    unittest.main()
