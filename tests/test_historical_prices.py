import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.historical_prices import parse_twse_stock_day


FIELDS = ["日期", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數", "註記"]


class HistoricalPriceTests(unittest.TestCase):
    def test_twse_monthly_rows_parse_and_keep_unadjusted_flag(self):
        payload = {
            "stat": "OK", "fields": FIELDS,
            "data": [["115/12/01", "1,000", "100,000", "99", "101", "98", "100", "1", "25", ""]]
        }
        rows = parse_twse_stock_day(payload, "2330", "2026-12")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["trade_date"], "2026-12-01")
        self.assertEqual(row["volume_shares"], 1000)
        self.assertEqual(row["turnover_twd"], 100000)
        self.assertEqual(row["close"], 100)
        self.assertEqual(row["price_adjustment"], "unadjusted")
        self.assertEqual(row["source_period"], "2026-12")

    def test_invalid_or_non_ok_status_is_not_silent_empty(self):
        with self.assertRaisesRegex(ValueError, "status"):
            parse_twse_stock_day({"stat": "查詢日期錯誤"}, "2330", "2026-12")

    def test_rows_outside_requested_month_are_filtered(self):
        payload = {
            "stat": "OK", "fields": FIELDS,
            "data": [["115/11/30", "1", "1", "1", "1", "1", "1", "0", "1", ""]]
        }
        self.assertEqual(parse_twse_stock_day(payload, "2330", "2026-12"), [])

    def test_compact_roc_date_and_leading_spaces(self):
        payload = {
            "stat": "OK", "fields": FIELDS,
            "data": [[" 1151202 ", "2", "2", "2", "2", "2", "2", "0", "1", ""]]
        }
        rows = parse_twse_stock_day(payload, "2330", "2026-12")
        self.assertEqual(rows[0]["trade_date"], "2026-12-02")

    def test_missing_columns_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "missing columns"):
            parse_twse_stock_day({"stat": "OK", "fields": ["日期"], "data": []}, "2330", "2026-12")


if __name__ == "__main__":
    unittest.main()


class TpexHistoricalPriceTests(unittest.TestCase):
    def test_tpex_lot_and_thousand_twd_units_are_normalized(self):
        from tw_swing.historical_prices import parse_tpex_trading_stock
        payload = {
            "stat": "ok",
            "tables": [{
                "fields": ["日 期", "成交張數", "成交仟元", "開盤", "最高", "最低", "收盤", "漲跌", "筆數"],
                "data": [["115/12/01", "13,313", "2,372,399", "177.00", "180.50", "174.00", "180.00", "5.00", "8046"]]
            }]
        }
        rows = parse_tpex_trading_stock(payload, "3105", "2026-12")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["trade_date"], "2026-12-01")
        self.assertEqual(row["volume_shares"], 13313000)
        self.assertEqual(row["turnover_twd"], 2372399000)
        self.assertEqual(row["close"], 180)
        self.assertEqual(row["price_adjustment"], "unadjusted")
        self.assertEqual(row["source_volume_unit"], "lots")
        self.assertEqual(row["source_turnover_unit"], "thousand_twd")

    def test_tpex_compact_roc_date_and_month_filter(self):
        from tw_swing.historical_prices import parse_tpex_trading_stock
        payload = {
            "tables": [{
                "fields": ["日 期", "成交仟股", "成交仟元", "開盤", "最高", "最低", "收盤", "漲跌", "筆數"],
                "data": [["1151202", "1", "2", "1", "1", "1", "1", "0", "1"],
                         ["115/11/30", "1", "2", "1", "1", "1", "1", "0", "1"]]
            }]
        }
        rows = parse_tpex_trading_stock(payload, "3105", "2026-12")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["trade_date"], "2026-12-02")
        self.assertEqual(rows[0]["volume_shares"], 1000)

    def test_tpex_missing_required_column_fails_closed(self):
        from tw_swing.historical_prices import parse_tpex_trading_stock
        with self.assertRaisesRegex(ValueError, "missing column"):
            parse_tpex_trading_stock({"fields": ["日 期"], "data": []}, "3105", "2026-12")
