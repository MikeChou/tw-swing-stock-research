import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.universe import build_observed_universe, build_verified_universe


class ObservedUniverseTests(unittest.TestCase):
    def test_keeps_markets_separate_and_labels_as_observed_not_master(self):
        snapshot = {"markets": {
            "TWSE": {"trade_date": "2026-12-04", "rows": [
                {"symbol": "2330", "name": "台積電"},
                {"symbol": "0050", "name": "ETF"},
                {"symbol": "12345", "name": "not common"},
            ]},
            "TPEX": {"trade_date": "2026-12-04", "rows": [
                {"symbol": "3105", "name": "穩懋"},
                {"symbol": "3105", "name": "duplicate"},
            ]},
        }}
        result = build_observed_universe(snapshot)
        self.assertFalse(result["complete_security_master"])
        self.assertFalse(result["industry_classification_complete"])
        self.assertEqual(result["universe_type"], "observed_four_digit_quote_candidates")
        self.assertEqual([(r["market"], r["symbol"]) for r in result["securities"]],
                         [("TPEx", "3105"), ("TWSE", "2330")])
        self.assertTrue(all(r["industry"] is None for r in result["securities"]))
        self.assertTrue(all(r["instrument_type"] == "unclassified" for r in result["securities"]))
        self.assertTrue(all(r["instrument_type_status"] == "not_verified_by_official_instrument_catalog"
                            for r in result["securities"]))
        self.assertTrue(all(r["membership_status"] == "observed_four_digit_quote_candidate_unclassified"
                            for r in result["securities"]))
        self.assertEqual(result["summary"]["TWSE"]["observed_candidates"], 1)
        self.assertEqual(result["summary"]["TPEx"]["observed_candidates"], 1)

    def test_does_not_guess_missing_market_or_trade_date(self):
        with self.assertRaisesRegex(ValueError, "no market data"):
            build_observed_universe({"markets": {}})
        with self.assertRaisesRegex(ValueError, "missing trade_date"):
            build_observed_universe({"markets": {"TWSE": {"rows": []}}})

    def test_empty_candidate_universe_fails(self):
        with self.assertRaisesRegex(ValueError, "no ordinary-share"):
            build_observed_universe({"markets": {
                "TWSE": {"trade_date": "2026-12-04", "rows": [{"symbol": "0050"}]}
            }})

    def test_verified_universe_intersects_quotes_with_official_ordinary_share_master(self):
        snapshot = {"markets": {
            "TWSE": {"trade_date": "2026-12-04", "rows": [
                {"symbol": "2330", "name": "台積電", "open": 100, "high": 105,
                 "low": 99, "close": 104, "volume": 1000, "turnover": 104000},
                {"symbol": "0050", "name": "ETF", "open": 50, "high": 51,
                 "low": 49, "close": 50, "volume": 1000, "turnover": 50000},
                {"symbol": "9999", "name": "not in master", "open": 10, "high": 11,
                 "low": 9, "close": 10, "volume": 100, "turnover": 1000},
                {"symbol": "8888", "name": "bad quote", "open": 10, "high": 8,
                 "low": 9, "close": 10, "volume": 100, "turnover": 1000},
            ]},
            "TPEX": {"trade_date": "2026-12-04", "rows": [
                {"symbol": "3105", "name": "穩懋", "open": 100, "high": 105,
                 "low": 99, "close": 104, "volume": 1000, "turnover": 104000},
            ]},
        }}
        masters = {"markets": {
            "TWSE": {"rows": [
                {"symbol": "2330", "name": "台積電", "instrument_type": "ordinary_share",
                 "industry_code": "24", "industry_name": "半導體業",
                 "industry_dictionary_version": "v1"},
                {"symbol": "9103", "name": "TDR", "instrument_type": "TDR",
                 "industry_code": None, "industry_name": None},
                {"symbol": "8888", "name": "invalid quote stock", "instrument_type": "ordinary_share",
                 "industry_code": "24", "industry_name": "半導體業"},
            ]},
            "TPEx": {"rows": [
                {"symbol": "3105", "name": "穩懋", "instrument_type": "ordinary_share",
                 "industry_code": "24", "industry_name": "半導體業",
                 "industry_dictionary_version": "v1"},
            ]},
        }}
        result = build_verified_universe(snapshot, masters)
        self.assertEqual(result["universe_type"], "verified_ordinary_share_snapshot_intersection")
        self.assertEqual([(x["market"], x["symbol"]) for x in result["securities"]],
                         [("TPEx", "3105"), ("TWSE", "2330")])
        self.assertTrue(all(x["instrument_type"] == "ordinary_share" for x in result["securities"]))
        self.assertEqual(result["summary"]["TWSE"]["quote_without_ordinary_master_count"], 2)
        self.assertEqual(result["summary"]["TWSE"]["master_without_valid_quote_count"], 2)
        reasons = {(x["symbol"], x["reason"]) for x in result["exclusions"]}
        self.assertIn(("0050", "not_confirmed_ordinary_share_in_official_master"), reasons)
        self.assertIn(("8888", "invalid_daily_quote:high_below_low"), reasons)

    def test_verified_universe_requires_both_market_sources(self):
        with self.assertRaisesRegex(ValueError, "both required"):
            build_verified_universe(
                {"markets": {"TWSE": {"trade_date": "2026-12-04", "rows": []}}},
                {"markets": {"TWSE": {"rows": [{"symbol": "2330"}]}}},
            )


if __name__ == "__main__":
    unittest.main()
