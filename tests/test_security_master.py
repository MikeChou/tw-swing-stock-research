import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.security_master import (
    parse_twse_security_master, parse_tpex_security_master,
    TWSE_MASTER_URL, TPEX_MASTER_URL,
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


if __name__ == "__main__":
    unittest.main()
