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

    def test_twse_official_t86_fields_normalize_exactly(self):
        row = {
            "證券代號": "2330",
            "外陸資買賣超股數(不含外資自營商)": "12,000",
            "投信買賣超股數": "-300",
            "自營商買賣超股數": "200",
            "三大法人買賣超股數": "11,900",
        }
        result = _normalize_flow(row, "TWSE")
        self.assertEqual(result["foreign_net"], 12000)
        self.assertEqual(result["trust_net"], -300)
        self.assertEqual(result["dealer_net"], 200)
        self.assertEqual(result["total_net"], 11900)
        self.assertTrue(result["usable"])

    def test_missing_institution_field_is_not_zero_filled(self):
        result = _normalize_flow({"Code": "2330", "ForeignNet": "10"}, "TWSE")
        self.assertFalse(result["usable"])
        self.assertIsNone(result.get("trust_net"))

    def test_institution_total_mismatch_is_quarantined(self):
        row = {
            "證券代號": "2330",
            "外陸資買賣超股數(不含外資自營商)": "12000",
            "投信買賣超股數": "-300",
            "自營商買賣超股數": "200",
            "三大法人買賣超股數": "12000",
        }
        result = _normalize_flow(row, "TWSE")
        self.assertFalse(result["usable"])
        self.assertFalse(result["reconciled"])
        self.assertEqual(result["reconciliation_difference"], -100)
        self.assertEqual(result["quality_issue"], "institution_total_mismatch")

    def test_missing_official_institution_total_is_not_usable(self):
        row = {
            "證券代號": "2330",
            "外陸資買賣超股數(不含外資自營商)": "12000",
            "投信買賣超股數": "-300",
            "自營商買賣超股數": "200",
        }
        result = _normalize_flow(row, "TWSE")
        self.assertFalse(result["usable"])
        self.assertIsNone(result["reconciliation_difference"])
        self.assertEqual(result["quality_issue"], "missing_official_total")

    def test_revenue_yoy_and_roc_period_normalize(self):
        result = _normalize_revenue({
            "公司代號": "2330", "資料年月": "11510",
            "出表日期": "1151110",
            "營業收入-去年同月增減(%)": "12.5"
        }, "TWSE")
        self.assertEqual(result["revenue_yoy_pct"], 12.5)
        self.assertEqual(result["period"], "11510")
        self.assertEqual(result["period_iso"], "2026-10")
        self.assertEqual(result["table_date"], "1151110")
        self.assertTrue(result["usable"])
        self.assertEqual(result["history_limitation"], "latest_period_only_no_point_in_time_history")

    def test_revenue_without_valid_period_is_not_usable(self):
        result = _normalize_revenue({
            "公司代號": "2330", "資料年月": "bad",
            "營業收入-去年同月增減(%)": "12.5"
        }, "TWSE")
        self.assertFalse(result["usable"])
        self.assertIsNone(result["period_iso"])

    def test_twse_array_table_rows(self):
        self.assertEqual(_rows({"fields": ["代號"], "data": [["2330"]]}), [{"代號": "2330"}])


if __name__ == "__main__":
    unittest.main()
