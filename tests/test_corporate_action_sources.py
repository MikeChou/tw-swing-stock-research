import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_sources import parse_twse_exright_results, parse_tpex_exright_prepost


class CorporateActionSourceTests(unittest.TestCase):
    def test_twse_twt49u_uses_official_reference_price(self):
        payload = {
            "stat": "OK",
            "fields": ["資料日期", "股票代號", "股票名稱", "除權息前收盤價", "除權息參考價", "權值+息值", "權/息"],
            "data": [["115年12月04日", "2345", "智邦", "1720.00", "1711.19", "8.807286", "權"]],
        }
        row = parse_twse_exright_results(payload)[0]
        self.assertEqual(row["market"], "TWSE")
        self.assertEqual(row["effective_date"], "2026-12-04")
        self.assertEqual(row["symbol"], "2345")
        self.assertEqual(row["previous_close"], 1720.0)
        self.assertEqual(row["reference_price"], 1711.19)
        self.assertAlmostEqual(row["adjustment_factor"], 1711.19/1720.0)

    def test_twse_bad_status_or_schema_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "status is not OK"):
            parse_twse_exright_results({"stat": "很抱歉"})
        with self.assertRaisesRegex(ValueError, "missing fields/data"):
            parse_twse_exright_results({"stat": "OK"})

    def test_tpex_prepost_maps_ratios_and_preserves_missing_prices(self):
        payload = [{
            "ExRrightsExDividendDate": "1151126",
            "SecuritiesCompanyCode": "6523", "CompanyName": "達爾膚",
            "ExRrightsExDividend": "除息", "StockDividendRatio": "0.00000000",
            "SubscriptionRatioToNewSharesIssued": "0.00000000",
            "SubscriptionPricePerShare": "0.00", "CashDividend": "4.00000000",
        }]
        row = parse_tpex_exright_prepost(payload)[0]
        self.assertEqual(row["effective_date"], "2026-11-26")
        self.assertEqual(row["symbol"], "6523")
        self.assertEqual(row["cash_dividend"], 4.0)
        self.assertIsNone(row["previous_close"])
        self.assertIsNone(row["reference_price"])

    def test_tpex_missing_code_or_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing security code"):
            parse_tpex_exright_prepost([{"ExRrightsExDividendDate": "1151126"}])
        with self.assertRaisesRegex(ValueError, "missing effective date"):
            parse_tpex_exright_prepost([{"SecuritiesCompanyCode": "6523"}])


if __name__ == "__main__":
    unittest.main()
