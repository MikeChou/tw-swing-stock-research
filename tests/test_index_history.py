import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from tw_swing.index_history import parse_twse_index_day, parse_tpex_index_day

class IndexHistoryTests(unittest.TestCase):
    def test_twse_price_and_total_return(self):
        p={"stat":"OK","date":"1151204","tables":[
          {"title":"價格指數(臺灣證券交易所)","fields":["指數","收盤指數"],"data":[["發行量加權股價指數","40,963.46"]]},
          {"title":"報酬指數(臺灣證券交易所)","fields":["報酬指數","收盤指數"],"data":[["發行量加權股價報酬指數","94,731.26"]]}]}
        r=parse_twse_index_day(p,"2026-12-04")
        self.assertEqual([x["index_type"] for x in r],["price","total_return"])
        self.assertAlmostEqual(r[1]["close"],94731.26)
    def test_tpex_price_and_total_return(self):
        p={"stat":"OK","date":"115/12/04","tables":[
          {"fields":["指數","收市指數"],"data":[["櫃買指數","317.90"]]},
          {"fields":["報酬指數","收市指數"],"data":[["櫃買指數","591.43"]]}]}
        r=parse_tpex_index_day(p,"2026-12-04")
        self.assertEqual([x["index_type"] for x in r],["price","total_return"])
        self.assertAlmostEqual(r[1]["close"],591.43)
    def test_rejects_date_mismatch(self):
        with self.assertRaisesRegex(ValueError,"date mismatch"):
            parse_twse_index_day({"stat":"OK","date":"1151203","tables":[]},"2026-12-04")
    def test_rejects_missing_benchmark_row(self):
        p={"stat":"OK","date":"1151204","tables":[{"title":"價格指數(臺灣證券交易所)","fields":["指數","收盤指數"],"data":[]}]}
        with self.assertRaisesRegex(ValueError,"missing benchmark row"):
            parse_twse_index_day(p,"2026-12-04")
if __name__ == "__main__": unittest.main()
