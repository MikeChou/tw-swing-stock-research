import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.security_master import (
    parse_twse_security_master, parse_tpex_security_master,
    TWSE_MASTER_URL, TPEX_MASTER_URL, classify_instrument_type,
)


class SecurityMasterTests(unittest.TestCase):
    def test_twse_maps_actual_chinese_fields(self):
        rows = parse_twse_security_master([{
            "出表日期": "1151204", "公司代號": "2330", "公司名稱": "台灣積體電路製造股份有限公司",
            "公司簡稱": "台積電", "產業別": "24", "上市日期": "861009",
            "營利事業統一編號": "22099131",
        }], fetched_at="2026-12-06T00:00:00+00:00")
        row = rows[0]
        self.assertEqual(row["market"], "TWSE")
        self.assertEqual(row["symbol"], "2330")
        self.assertEqual(row["name"], "台積電")
        self.assertEqual(row["company_name"], "台灣積體電路製造股份有限公司")
        self.assertEqual(row["industry_code"], "24")
        self.assertEqual(row["industry_name"], "半導體業")
        self.assertEqual(row["listing_date"], "861009")
        self.assertEqual(row["source_endpoint"], TWSE_MASTER_URL)
        self.assertEqual(row["instrument_type"], "ordinary_share")

    def test_tpex_maps_actual_english_fields(self):
        rows = parse_tpex_security_master([{
            "Date": "1151201", "SecuritiesCompanyCode": "6123",
            "CompanyName": "上奇科技股份有限公司", "CompanyAbbreviation": "上奇",
            "SecuritiesIndustryCode": "30", "DateOfListing": "0910123",
            "UnifiedBusinessNo.": "86123456",
        }])
        row = rows[0]
        self.assertEqual(row["market"], "TPEx")
        self.assertEqual(row["symbol"], "6123")
        self.assertEqual(row["name"], "上奇")
        self.assertEqual(row["industry_code"], "30")
        self.assertEqual(row["unified_business_no"], "86123456")
        self.assertEqual(row["source_endpoint"], TPEX_MASTER_URL)
        self.assertEqual(row["instrument_type"], "ordinary_share")

    def test_missing_required_fields_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "company code"):
            parse_twse_security_master([{"公司名稱": "無代碼"}])
        with self.assertRaisesRegex(ValueError, "company name"):
            parse_tpex_security_master([{"SecuritiesCompanyCode": "3105"}])

    def test_empty_or_wrong_payload_fails_closed(self):
        for payload in ([], {}, None):
            with self.assertRaisesRegex(ValueError, "non-empty JSON array"):
                parse_twse_security_master(payload)

    def test_duplicate_codes_are_rejected(self):
        payload = [
            {"公司代號": "2330", "公司名稱": "台積電"},
            {"公司代號": "2330", "公司名稱": "重複"},
        ]
        with self.assertRaisesRegex(ValueError, "duplicate company code"):
            parse_twse_security_master(payload)

    def test_non_numeric_industry_code_is_not_silently_accepted(self):
        with self.assertRaisesRegex(ValueError, "invalid industry code"):
            parse_tpex_security_master([{
                "SecuritiesCompanyCode": "3105", "CompanyName": "穩懋",
                "SecuritiesIndustryCode": "半導體",
            }])

    def test_single_digit_industry_code_is_zero_padded(self):
        row = parse_twse_security_master([{
            "公司代號": "1234", "公司名稱": "測試公司", "產業別": "2"
        }])[0]
        self.assertEqual(row["industry_code"], "02")
        self.assertEqual(row["industry_name"], "食品工業")

    def test_unknown_industry_code_is_reported_not_falsely_complete(self):
        from unittest.mock import patch
        import tw_swing.security_master as master
        rows = [
            {"market": "TWSE", "symbol": "1234", "industry_code": "99", "industry_name": None, "instrument_type": "unclassified"},
            {"market": "TWSE", "symbol": "5678", "industry_code": "24", "industry_name": "半導體業", "instrument_type": "unclassified"},
        ]
        with patch.object(master, "fetch_twse_security_master", return_value=rows), patch.object(master, "fetch_tpex_security_master", return_value=rows):
            result = master.collect_security_masters()
        twse = result["markets"]["TWSE"]
        self.assertFalse(twse["industry_classification_complete"])
        self.assertEqual(twse["industry_name_mapped_count"], 1)
        self.assertEqual(twse["unknown_industry_codes"], ["99"])
        self.assertFalse(twse["instrument_type_classification_complete"])
        self.assertFalse(result["point_in_time_industry_history"])

    def test_official_code_rules_classify_tdr_and_preferred_shares(self):
        self.assertEqual(classify_instrument_type("TWSE", "9103")[0], "TDR")
        self.assertEqual(classify_instrument_type("TWSE", "910322")[0], "TDR")
        self.assertEqual(classify_instrument_type("TWSE", "9201")[0], "TDR")
        self.assertEqual(classify_instrument_type("TPEx", "6123A")[0], "preferred_share")
        self.assertEqual(classify_instrument_type("TPEx", "6123")[0], "ordinary_share")
        self.assertEqual(classify_instrument_type("TWSE", "2330")[0], "ordinary_share")
        self.assertEqual(classify_instrument_type("TWSE", "0050")[0], "ETF")
        self.assertEqual(classify_instrument_type("TWSE", "00679B")[0], "ETF")
        self.assertEqual(classify_instrument_type("TWSE", "030001")[0], "warrant")
        self.assertEqual(classify_instrument_type("TWSE", "03000P")[0], "warrant")
        self.assertEqual(classify_instrument_type("TPEx", "700001")[0], "warrant")
        self.assertEqual(classify_instrument_type("TPEx", "6123")[0], "ordinary_share")

    def test_twse_tdr_industry_marker_is_not_mapped_as_industry(self):
        row = parse_twse_security_master([{
            "公司代號": "910322", "公司名稱": "康師傅控股有限公司",
            "公司簡稱": "康師傅-DR", "產業別": "91",
        }])[0]
        self.assertEqual(row["instrument_type"], "TDR")
        self.assertEqual(row["source_industry_code"], "91")
        self.assertIsNone(row["industry_code"])
        self.assertIsNone(row["industry_name"])


if __name__ == "__main__":
    unittest.main()
