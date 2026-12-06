import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.industry_codes import industry_name
from tw_swing.security_master import parse_twse_security_master, parse_tpex_security_master


class IndustryCodeTests(unittest.TestCase):
    def test_market_specific_labels_are_not_collapsed(self):
        self.assertEqual(industry_name("TWSE", "17"), "金融保險")
        self.assertEqual(industry_name("TPEx", "17"), "金融業")
        self.assertEqual(industry_name("TWSE", "22"), "生技醫療業")
        self.assertEqual(industry_name("TPEx", "22"), "生技醫療")

    def test_unknown_codes_remain_unmapped(self):
        self.assertIsNone(industry_name("TWSE", "99"))
        self.assertIsNone(industry_name("TPEx", "01"))

    def test_market_must_be_explicit(self):
        with self.assertRaisesRegex(ValueError, "unsupported market"):
            industry_name("OTHER", "24")

    def test_master_parser_applies_market_dictionary(self):
        twse = parse_twse_security_master([{
            "公司代號": "2330", "公司名稱": "台灣積體電路製造股份有限公司",
            "公司簡稱": "台積電", "產業別": "24",
        }])[0]
        tpex = parse_tpex_security_master([{
            "SecuritiesCompanyCode": "3105", "CompanyName": "穩懋半導體股份有限公司",
            "CompanyAbbreviation": "穩懋", "SecuritiesIndustryCode": "24",
        }])[0]
        self.assertEqual(twse["industry_name"], "半導體業")
        self.assertEqual(tpex["industry_name"], "半導體業")
        self.assertEqual(twse["industry_dictionary_version"], "2026-12-06")


if __name__ == "__main__":
    unittest.main()
