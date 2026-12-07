import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.research_pipeline import build_s0_research_result

ASOF = "2026-12-04"
CUTOFF = "2026-12-04T23:59:00+08:00"
DATES = [(date(2026, 12, 4) - timedelta(days=i)).isoformat()
         for i in range(100)
         if (date(2026, 12, 4) - timedelta(days=i)).weekday() < 5]
DATES = sorted(DATES)[-60:]


def fixture(symbol, market):
    security = {"market": market, "symbol": symbol, "name": "測試" + symbol,
                "listing_status": "listed", "instrument_type": "common_stock"}
    prices = [{"market": market, "symbol": symbol, "trade_date": d,
               "close": 100 + i * .2, "adjusted_close": None,
               "volume_shares": 1000 + i}
              for i, d in enumerate(DATES)]
    flows = [{"market": market, "symbol": symbol, "trade_date": d,
              "foreign_net": 10, "trust_net": 5, "dealer_net": -2,
              "total_net": 13, "available_at": CUTOFF}
             for d in DATES[-20:]]
    revenue = [{"market": market, "symbol": symbol, "revenue_month": m,
                "revenue_yoy_pct": .12, "revenue_3m_trend": .08,
                "available_at": CUTOFF}
               for m in ("2026-09-01", "2026-10-01", "2026-11-01")]
    valuation = [{"market": market, "symbol": symbol, "pe": 22, "eps": 5.2,
                  "available_at": "2026-12-03T12:00:00+08:00"}]
    industry = [{"market": market, "symbol": symbol, "trade_date": ASOF,
                 "sector_rs20": .05, "sector_breadth": .7, "certified": True}]
    return [security], prices, flows, revenue, valuation, industry


def build(parts, *, limit=5):
    securities, prices, flows, revenue, valuation, industry = parts
    return build_s0_research_result(
        securities=securities, prices=prices,
        market_trade_dates={"TWSE": DATES, "TPEX": DATES},
        institutional=flows, revenue=revenue, valuation=valuation,
        industry=industry, as_of_date=ASOF, as_of_timestamp=CUTOFF,
        limit=limit,
    )


class ResearchPipelineTests(unittest.TestCase):
    def test_five_stock_end_to_end_across_both_markets(self):
        samples = [fixture("2330", "TWSE"), fixture("2454", "TWSE"),
                   fixture("2317", "TWSE"), fixture("3105", "TPEx"),
                   fixture("6488", "TPEx")]
        flattened = [sum((sample[i] for sample in samples), []) for i in range(6)]
        result = build(flattened)
        self.assertEqual(result["candidate_count"], 5)
        self.assertEqual(result["source_eligible_count"], 5)
        self.assertEqual(result["source_excluded_count"], 0)
        self.assertEqual(result["markets"]["TWSE"]["scored"], 3)
        self.assertEqual(result["markets"]["TPEX"]["scored"], 2)
        self.assertEqual([item["rank"] for item in result["items"]], [1, 2, 3, 4, 5])
        self.assertTrue(all(round(sum(item["score_components"].values()), 2) == item["score"]
                            for item in result["items"]))
        self.assertIn("2330", result["source_provenance"])

    def test_bad_source_record_is_excluded_and_good_stock_still_scores(self):
        good = fixture("2330", "TWSE")
        bad = fixture("3105", "TPEx")
        bad[3].pop()
        flat = [good[i] + bad[i] for i in range(6)]
        result = build(flat)
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["source_excluded_count"], 1)
        self.assertEqual(result["items"][0]["symbol"], "2330")
        self.assertEqual(result["excluded"][0]["reason"],
                         "insufficient_point_in_time_revenue_history")

    def test_limit_does_not_change_total_eligible_count(self):
        samples = [fixture("2330", "TWSE"), fixture("3105", "TPEx")]
        flat = [sum((sample[i] for sample in samples), []) for i in range(6)]
        result = build(flat, limit=1)
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["eligible_count"], 2)


if __name__ == "__main__":
    unittest.main()
