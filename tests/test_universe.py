import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.universe import build_observed_universe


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


if __name__ == "__main__":
    unittest.main()
