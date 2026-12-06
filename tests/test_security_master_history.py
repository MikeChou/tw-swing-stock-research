import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.security_master_history import (
    parse_roc_date, build_observation_records, point_in_time_record,
    build_official_industry_change_record,
)


class SecurityMasterHistoryTests(unittest.TestCase):
    def test_parse_roc_dates(self):
        self.assertEqual(parse_roc_date("1151205"), date(2026, 12, 5))
        self.assertEqual(parse_roc_date("861009"), date(1997, 10, 9))
        self.assertEqual(parse_roc_date("20261205"), date(2026, 12, 5))
        self.assertIsNone(parse_roc_date(""))

    def test_invalid_date_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_roc_date("11513")

    def test_current_snapshot_is_observation_only_not_backdated(self):
        rows = build_observation_records([{
            "market": "TWSE", "symbol": "2330", "name": "台積電",
            "industry_code": "24", "industry_name": "半導體業",
            "instrument_type": "ordinary_share", "source_report_date": "1151205",
            "listing_date": "860910", "source_endpoint": "https://example.invalid",
        }], observed_at="2026-12-06T00:00:00+00:00")
        row = rows[0]
        self.assertEqual(row["source_report_date"], "2026-12-05")
        self.assertEqual(row["listing_date"], "1997-09-10")
        self.assertIsNone(row["valid_from"])
        self.assertEqual(row["effective_date_basis"], "observation_only")
        self.assertEqual(len(row["source_payload_sha256"]), 64)

    def test_observation_only_never_answers_historical_membership(self):
        rows = build_observation_records([{
            "market": "TPEx", "symbol": "3105", "industry_code": "24",
        }], observed_at="2026-12-06T00:00:00+00:00")
        self.assertIsNone(point_in_time_record(rows, "TPEx", "3105", "2024-01-01"))

    def test_verified_interval_respects_half_open_dates(self):
        rows = [{
            "market": "TWSE", "symbol": "2330",
            "effective_date_basis": "official_effective_date",
            "valid_from": "2024-07-01", "valid_to": "2025-01-01",
            "industry_code": "24",
        }]
        self.assertIsNone(point_in_time_record(rows, "TWSE", "2330", "2024-06-30"))
        self.assertEqual(point_in_time_record(rows, "TWSE", "2330", "2024-07-01")["industry_code"], "24")
        self.assertIsNone(point_in_time_record(rows, "TWSE", "2330", "2025-01-01"))

    def test_official_industry_change_uses_explicit_effective_date(self):
        row = build_official_industry_change_record(
            market="TPEx", symbol="1595", company_name="川寶科技股份有限公司",
            old_industry_code="28", old_industry_name="電子零組件業",
            new_industry_code="24", new_industry_name="半導體業",
            effective_date="2026-06-01",
            observed_at="2026-12-06T00:00:00+00:00",
            source_endpoint="https://www.tpex.org.tw/storage/eb_data/11505/11502011171.html",
            raw_payload={"notice_no":"11502011171"},
        )
        self.assertEqual(row["valid_from"], "2026-06-01")
        self.assertEqual(row["effective_date_basis"], "official_effective_date")
        self.assertEqual(row["industry_code"], "24")
        self.assertEqual(row["observed_at"], "2026-12-06T00:00:00+00:00")
        self.assertEqual(point_in_time_record([row], "TPEx", "1595", "2026-05-31"), None)
        self.assertEqual(point_in_time_record([row], "TPEx", "1595", "2026-06-01")["industry_code"], "24")

    def test_industry_change_without_real_change_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must change"):
            build_official_industry_change_record(
                market="TPEx", symbol="1595", company_name="川寶",
                old_industry_code="24", old_industry_name="半導體業",
                new_industry_code="24", new_industry_name="半導體業",
                effective_date="2026-06-01", observed_at="2026-12-06T00:00:00Z",
                source_endpoint="https://example.invalid", raw_payload={},
            )

    def test_overlapping_verified_intervals_are_rejected(self):
        base = {"market":"TWSE","symbol":"2330","effective_date_basis":"official_effective_date","valid_from":"2024-01-01","valid_to":None}
        with self.assertRaisesRegex(ValueError, "overlapping"):
            point_in_time_record([base, dict(base)], "TWSE", "2330", "2024-06-01")


if __name__ == "__main__":
    unittest.main()
