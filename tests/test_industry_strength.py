import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.industry_strength import aggregate_industry_strength

class IndustryStrengthTests(unittest.TestCase):
    def test_aggregates_market_industry_and_breadth(self):
        rows = [{"market":"TWSE","symbol":"A","industry_code":"01","industry_dictionary_version":"v1","relative_20":.1,"relative_60":.2},
                {"market":"TWSE","symbol":"B","industry_code":"01","industry_dictionary_version":"v1","relative_20":-.1,"relative_60":.1},
                {"market":"TWSE","symbol":"C","industry_code":"01","industry_dictionary_version":"v1","relative_20":.3,"relative_60":-.1}]
        result = aggregate_industry_strength(rows)[0]
        self.assertEqual(result["member_count"], 3)
        self.assertAlmostEqual(result["median_relative_20"], .1)
        self.assertAlmostEqual(result["positive_breadth_20"], 2/3)
        self.assertEqual(result["leaders"][0], "C")
    def test_never_merges_same_industry_code_across_markets(self):
        rows = []
        for market in ("TWSE", "TPEx"):
            for symbol in ("A","B","C"):
                rows.append({"market":market,"symbol":symbol,"industry_code":"01","industry_dictionary_version":"v1","relative_20":.1,"relative_60":.2})
        self.assertEqual({r["market"] for r in aggregate_industry_strength(rows)}, {"TWSE","TPEx"})
    def test_never_merges_dictionary_versions(self):
        rows = [{"market":"TWSE","symbol":s,"industry_code":"01","industry_dictionary_version":v,"relative_20":.1,"relative_60":.2}
                for v, symbols in (("v1",("A","B","C")),("v2",("D","E","F"))) for s in symbols]
        self.assertEqual({r["industry_dictionary_version"] for r in aggregate_industry_strength(rows)}, {"v1","v2"})
    def test_missing_values_and_small_groups_are_excluded(self):
        rows = [{"market":"TWSE","symbol":"A","industry_code":"01","industry_dictionary_version":"v1","relative_20":.1,"relative_60":.2},
                {"market":"TWSE","symbol":"B","industry_code":"01","industry_dictionary_version":"v1","relative_20":None,"relative_60":.2}]
        self.assertEqual(aggregate_industry_strength(rows), [])
    def test_duplicate_stock_metric_rejected(self):
        row={"market":"TWSE","symbol":"A","industry_code":"01","industry_dictionary_version":"v1","relative_20":.1,"relative_60":.2}
        with self.assertRaisesRegex(ValueError, "duplicate"): aggregate_industry_strength([row,row])

if __name__ == "__main__": unittest.main()