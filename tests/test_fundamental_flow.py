import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.fundamental_flow import _normalize_flow, _normalize_revenue, _rows


class FundamentalFlowTests(unittest.TestCase):
    def test_tpex_flow_official_fields_normalize(self):
        row = {
            "SecuritiesCompanyCode": "6488",
            " Foreign Investors include Mainland Area Investors (Foreign Dealers excluded)-Difference ": "1,200",
            "SecuritiesInvestmentTrustCompanies-Difference": "300",
            "Dealers-Difference": "-50",
            "TotalDifference": "1,450",
        }
        result = _normalize_flow(row, "TPEX")
        self.assertEqual(result["symbol"], "6488")
        self.assertEqual(result["foreign_net"], 1200)
        self.assertEqual(result["trust_net"], 300)
        self.assertEqual(result["dealer_net"], -50)
        self.assertEqual(result["total_net"], 1450)
        self.assertTrue(result["usable"])

    def test_missing_institution_field_is_not_zero_filled(self):
        result = _normalize_flow({"Code": "2330", "ForeignNet": "10"}, "TWSE")
        self.assertFalse(result["usable"])
        self.assertIsNone(result.get("trust_net"))

    def test_revenue_yoy_normalizes(self):
        result = _normalize_revenue({
            "公司代號": "2330", "資料年月": "11510",
            "營業收入-去年同月增減(%)": "12.5"
        }, "TWSE")
        self.assertEqual(result["revenue_yoy_pct"], 12.5)
        self.assertEqual(result["period"], "11510")
        self.assertTrue(result["usable"])

    def test_twse_array_table_rows(self):
        self.assertEqual(_rows({"fields": ["代號"], "data": [["2330"]]}), [{"代號": "2330"}])


if __name__ == "__main__":
    unittest.main()
