import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.research_output import build_research_watchlist


def inputs():
    return {
        "closes": [100 + i * 0.2 for i in range(60)],
        "volumes": [1000] * 20 + [1500],
        "sector_rs20": 0.05, "revenue_yoy": 0.12, "revenue_3m_trend": 0.08,
        "foreign_net_5": 100, "trust_net_5": 20, "dealer_net_5": -10,
        "foreign_net_20": 300, "trust_net_20": 50, "dealer_net_20": -20,
        "pe": 22, "eps": 5.2, "sector_breadth": 0.7,
    }


def record(market="TWSE", symbol="2330"):
    return {"market": market, "symbol": symbol, "name": "測試股票",
            "trade_date": "2026-12-04", "score_inputs": inputs()}


class ResearchOutputTests(unittest.TestCase):
    def test_returns_explainable_ranked_candidate(self):
        result = build_research_watchlist([record()])
        self.assertEqual(result["candidate_count"], 1)
        item = result["items"][0]
        self.assertEqual(item["rank"], 1)
        self.assertEqual(item["model_version"], "0.1-provisional")
        self.assertEqual(set(item["analysis_modules"]),
                         {"industry", "fundamental", "institutional", "technical",
                          "volume", "valuation", "risk"})
        self.assertEqual(round(sum(item["score_components"].values()), 2), item["score"])
        self.assertTrue(item["reasons"])
        self.assertTrue(item["observation_conditions"])
        self.assertIn("不自動決定投入金額", item["position_guidance"])

    def test_missing_fundamental_input_is_excluded_not_zero_filled(self):
        bad = record("TPEX", "3105")
        bad["score_inputs"]["revenue_yoy"] = None
        result = build_research_watchlist([record(), bad])
        self.assertEqual(result["eligible_count"], 1)
        self.assertEqual(result["ignored_count"], 1)
        self.assertEqual(result["excluded"][0]["reason"], "missing_required_scoring_input")
        self.assertEqual(result["markets"]["TPEX"]["ignored"], 1)

    def test_market_isolation_and_limit(self):
        result = build_research_watchlist([
            record("TWSE", "2330"), record("TPEX", "3105"),
            record("INVALID", "9999")
        ], limit=1)
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["items"][0]["rank"], 1)
        self.assertEqual(result["ignored_count"], 1)
        self.assertEqual(result["excluded"][0]["reason"], "unsupported_or_missing_market")

    def test_limit_must_be_positive(self):
        with self.assertRaisesRegex(ValueError, "limit_must_be_positive_integer"):
            build_research_watchlist([], limit=0)


if __name__ == "__main__":
    unittest.main()
