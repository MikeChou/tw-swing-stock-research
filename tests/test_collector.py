import os
import sys
import unittest
import io
import urllib.error
from unittest.mock import patch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.collector import _normalize, fetch_json
from tw_swing.rank_snapshot import build_snapshot_watchlist


class CollectorTests(unittest.TestCase):
    def test_fetch_json_retries_transient_cloudflare_error(self):
        failure = urllib.error.HTTPError("https://example.test/data", 525, "SSL handshake failed", None, None)
        success = io.BytesIO(b'{"ok":true}')
        success.status = 200
        with patch("tw_swing.collector.urllib.request.urlopen", side_effect=[failure, success]) as opener, \
             patch("tw_swing.collector.time.sleep") as sleeper:
            self.assertEqual(fetch_json("https://example.test/data"), {"ok": True})
        self.assertEqual(opener.call_count, 2)
        sleeper.assert_called_once_with(0.5)

    def test_fetch_json_does_not_retry_permanent_client_error(self):
        failure = urllib.error.HTTPError("https://example.test/data", 404, "Not Found", None, None)
        with patch("tw_swing.collector.urllib.request.urlopen", side_effect=failure) as opener, \
             patch("tw_swing.collector.time.sleep") as sleeper:
            with self.assertRaises(urllib.error.HTTPError):
                fetch_json("https://example.test/data")
        opener.assert_called_once()
        sleeper.assert_not_called()

    def test_twse_normalize(self):
        row = {"Code": "2330", "Name": "台積電", "Date": "1151204",
               "OpeningPrice": "1000", "HighestPrice": "1010", "LowestPrice": "990",
               "ClosingPrice": "1005", "TradeVolume": "123000", "TradeValue": "123000000",
               "Change": "5"}
        result = _normalize(row, "TWSE")
        self.assertEqual(result["trade_date"], "2026-12-04")
        self.assertEqual(result["symbol"], "2330")
        self.assertEqual(result["close"], 1005)

    def test_tpex_normalize(self):
        row = {"SecuritiesCompanyCode": "6488", "CompanyName": "環球晶",
               "Date": "1151204", "Open": "500", "High": "510", "Low": "495",
               "Close": "505", "TradingShares": "10000", "TransactionAmount": "5050000",
               "Change": "5"}
        result = _normalize(row, "TPEX")
        self.assertEqual(result["market"], "TPEX")
        self.assertEqual(result["volume"], 10000)

    def test_ranking_excludes_bad_data_and_marks_snapshot_only(self):
        payload = {"markets": {"TWSE": {"trade_date": "2026-12-04", "rows": [
            {"market":"TWSE","symbol":"2330","open":100,"high":110,"low":99,"close":108,
             "volume":1000,"turnover":100000,"change":8},
            {"market":"TWSE","symbol":"1234","open":None,"high":10,"low":9,"close":9.5,
             "volume":100,"turnover":1000,"change":0},
        ]}}}
        result = build_snapshot_watchlist(payload)
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["ignored_count"], 1)
        self.assertEqual(result["ranking_type"], "daily_snapshot_watchlist")


if __name__ == "__main__":
    unittest.main()
