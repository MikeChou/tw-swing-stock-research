import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.corporate_action_sources import parse_twse_exright_results, parse_tpex_exright_prepost, parse_tpex_exright_results, parse_twse_capital_reduction_results, parse_tpex_capital_reduction_results, parse_tpex_par_value_change_results, parse_twse_par_value_change_results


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

    def test_twse_official_result_rejects_zero_or_negative_prices(self):
        fields = ["資料日期", "股票代號", "除權息前收盤價", "除權息參考價", "權/息"]
        for previous, reference in [("0", "10"), ("10", "0"), ("-1", "10")]:
            payload = {"stat": "OK", "fields": fields,
                       "data": [["115年12月04日", "2330", previous, reference, "息"]]}
            with self.assertRaisesRegex(ValueError, "invalid"):
                parse_twse_exright_results(payload)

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


    def test_tpex_official_result_uses_exchange_reference_price(self):
        payload = {
            "stat": "ok", "date": "20231201~20240331",
            "tables": [{
                "fields": ["除權息日期", "代號", "名稱", "除權息前收盤價", "除權息參考價", "權/息"],
                "data": [["113/03/18", "3105", "穩懋", "133.00", "131.00", "息"]],
            }],
        }
        row = parse_tpex_exright_results(payload)[0]
        self.assertEqual(row["market"], "TPEx")
        self.assertEqual(row["symbol"], "3105")
        self.assertEqual(row["effective_date"], "2024-03-18")
        self.assertEqual(row["previous_close"], 133.0)
        self.assertEqual(row["reference_price"], 131.0)
        self.assertAlmostEqual(row["adjustment_factor"], 131.0 / 133.0)
        self.assertEqual(row["source_record_type"], "official_daily_result")

    def test_tpex_official_result_rejects_empty_or_missing_prices(self):
        with self.assertRaisesRegex(ValueError, "no populated result table"):
            parse_tpex_exright_results({"stat": "ok", "tables": [{"fields": [], "data": []}]})
        payload = {
            "stat": "ok",
            "tables": [{"fields": ["除權息日期", "代號", "名稱", "除權息前收盤價", "除權息參考價", "權/息"],
                        "data": [["113/03/18", "3105", "穩懋", "", "131.0", "息"]]}],
        }
        with self.assertRaisesRegex(ValueError, "missing required"):
            parse_tpex_exright_results(payload)

    def test_twse_capital_reduction_result_maps_official_reference_price(self):
        payload = {
            "stat": "OK",
            "fields": ["恢復買賣日期", "股票代號", "名稱", "停止買賣前收盤價格",
                       "恢復買賣參考價", "漲停價格", "跌停價格", "開盤競價基準",
                       "除權參考價", "減資原因", "詳細資料"],
            "data": [["112/08/28", "2614", "東森", "14.90", "23.62", "25.95",
                      "21.30", "23.60", "--", "彌補虧損", ""]],
        }
        row = parse_twse_capital_reduction_results(payload)[0]
        self.assertEqual(row["effective_date"], "2023-08-28")
        self.assertEqual(row["event_type"], "capital_reduction")
        self.assertEqual(row["previous_close"], 14.90)
        self.assertEqual(row["reference_price"], 23.62)
        self.assertAlmostEqual(row["adjustment_factor"], 23.62 / 14.90)

    def test_tpex_capital_reduction_result_maps_official_reference_price(self):
        payload = {
            "stat": "ok",
            "tables": [{
                "fields": ["恢復買賣日期", "股票代號", "名稱", "最後交易日之收盤價格",
                           "減資恢復買賣開始日參考價格", "漲停價格", "跌停價格",
                           "開始交易基準價", "除權參考價", "減資原因", "詳細資料"],
                "data": [["1120710", "4192", "杏國", "17.80", "66.63", "73.20",
                          "60.00", "66.60", "0.00", "彌補虧損", ""]],
            }],
        }
        row = parse_tpex_capital_reduction_results(payload)[0]
        self.assertEqual(row["effective_date"], "2023-07-10")
        self.assertEqual(row["event_type"], "capital_reduction")
        self.assertEqual(row["previous_close"], 17.80)
        self.assertEqual(row["reference_price"], 66.63)
        self.assertAlmostEqual(row["adjustment_factor"], 66.63 / 17.80)



    def test_twse_par_value_change_result_maps_official_reference_price(self):
        payload = {
            "stat": "OK",
            "fields": ["恢復買賣日期", "股票代號", "名稱", "停止買賣前收盤價格",
                       "恢復買賣參考價", "漲停價格", "跌停價格", "開盤競價基準", "詳細資料"],
            "data": [["113/11/11", "8476", "台境", "58.80", "29.40",
                      "32.30", "26.50", "29.40", ""]],
        }
        row = parse_twse_par_value_change_results(payload)[0]
        self.assertEqual(row["effective_date"], "2024-11-11")
        self.assertEqual(row["event_type"], "par_value_change")
        self.assertEqual(row["previous_close"], 58.8)
        self.assertEqual(row["reference_price"], 29.4)
        self.assertAlmostEqual(row["adjustment_factor"], 0.5)

    def test_tpex_par_value_change_result_maps_official_reference_price(self):
        payload = {
            "stat": "ok",
            "tables": [{
                "fields": ["恢復買賣日期", "證券代號", "證券名稱", "最後交易日之收盤價格",
                           "恢復買賣開始參考價", "漲停價格", "跌停價格", "開始交易基準價", "詳細資料"],
                "data": [["1130909", "6763", "綠界科技*", "491.00", "49.10",
                          "54.00", "44.20", "49.10", ""]],
            }],
        }
        row = parse_tpex_par_value_change_results(payload)[0]
        self.assertEqual(row["effective_date"], "2024-09-09")
        self.assertEqual(row["event_type"], "par_value_change")
        self.assertEqual(row["previous_close"], 491.0)
        self.assertEqual(row["reference_price"], 49.1)
        self.assertAlmostEqual(row["adjustment_factor"], 0.1)


    def test_tpex_capital_reduction_skips_empty_table_before_populated_result(self):
        payload = {"stat": "ok", "tables": [
            {"fields": ["placeholder"], "data": []},
            {"fields": ["恢復買賣日期", "股票代號", "名稱", "最後交易日之收盤價格",
                        "減資恢復買賣開始日參考價格", "漲停價格", "跌停價格",
                        "開始交易基準價", "除權參考價", "減資原因", "詳細資料"],
             "data": [["1120710", "4192", "杏國", "17.80", "66.63", "73.20",
                       "60.00", "66.60", "0.00", "彌補虧損", ""]]},
        ]}
        row = parse_tpex_capital_reduction_results(payload)[0]
        self.assertEqual(row["symbol"], "4192")
        self.assertAlmostEqual(row["adjustment_factor"], 66.63 / 17.80)

    def test_tpex_par_value_change_skips_empty_table_before_populated_result(self):
        payload = {"stat": "ok", "tables": [
            {"fields": ["placeholder"], "data": []},
            {"fields": ["恢復買賣日期", "證券代號", "證券名稱", "最後交易日之收盤價格",
                        "恢復買賣開始參考價", "漲停價格", "跌停價格", "開始交易基準價", "詳細資料"],
             "data": [["1130909", "6763", "綠界科技*", "491.00", "49.10",
                       "54.00", "44.20", "49.10", ""]]},
        ]}
        row = parse_tpex_par_value_change_results(payload)[0]
        self.assertEqual(row["symbol"], "6763")
        self.assertAlmostEqual(row["adjustment_factor"], 0.1)

    def test_capital_reduction_parsers_reject_missing_official_prices(self):
        twse = {"stat": "OK", "fields": ["恢復買賣日期", "股票代號", "停止買賣前收盤價格",
                "恢復買賣參考價", "減資原因"],
                "data": [["112/08/28", "2614", "", "23.62", "彌補虧損"]]}
        with self.assertRaisesRegex(ValueError, "missing required"):
            parse_twse_capital_reduction_results(twse)


if __name__ == "__main__":
    unittest.main()
