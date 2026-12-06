import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.security_master import (
    parse_twse_security_master, parse_tpex_security_master,
    TWSE_MASTER_URL, TPEX_MASTER_URL,
)


class SecurityMasterTests(unittest.TestCase):
    def test_twse_maps_official_chinese_fields_and_keeps_market(self):
        rows = parse_twse_security_master([{
            "出表日期": "1151204", "公司代號": "2330", "公司名稱": "台灣積體電路製造股份有限公司",
            "公司簡稱": "台積電", "產業別": "半導體業", "上市日期": "861009",
        }], fetched_at="2026-12-06T00:00:00+00:00")
        self.assertEqual(rows[0]["market"], "TWSE")
        self.assertEqual(rows[0]["symbol"], "2330")
        self.assertEqual(rows[0]["industry_name"], "半導體業")
        self.assertEqual(rows[0]["effective_from"], None)
        self.assertEqual(rows[0]["source_endpoint"], TWSE_MASTER_URL)

    def test_tpex_uses_independent_market_and_endpoint(self):
        rows = parse_tpex_security_master([{
            "公司代號": "3105", "公司名稱": "穩懋半導體股份有限公司", "產業別": "半導體業",
            "上櫃日期": "960312",
        }])
        self.assertEqual(rows[0]["market"], "TPEx")
        self.assertEqual(rows[0]["symbol"], "3105")
        self.assertEqual(rows[0]["source_endpoint"], TPEX_MASTER_URL)

    def test_missing_required_fields_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "company code"):
            parse_twse_security_master([{"公司名稱": "無代碼"}])
        with self.assertRaisesRegex(ValueError, "company name"):
            parse_tpex_security_master([{"公司代號": "3105"}])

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


if __name__ == "__main__":
    unittest.main()
