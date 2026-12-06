import os,sys,tempfile,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.index_store import IndexHistoryStore
class IndexStoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.store=IndexHistoryStore(os.path.join(self.tmp.name,"idx.sqlite"))
  self.row={"market":"TWSE","index_code":"TAIEX","index_type":"total_return","trade_date":"2026-12-04","close":94731.26,"price_adjustment":"total_return_index","source_endpoint":"https://example.invalid","source_payload_sha256":"abc","raw_source_record":["TAIEX_TR","94731.26"]}
 def tearDown(self): self.tmp.cleanup()
 def test_insert_and_read_series(self):
  self.store.insert_rows([self.row],"2026-12-04T16:00:00+08:00"); rows=self.store.get_series("TWSE","TAIEX","total_return")
  self.assertEqual(rows[0]["price_adjustment"],"total_return_index"); self.assertEqual(rows[0]["adjusted_close"],94731.26)
 def test_duplicate_evidence_is_idempotent(self):
  self.assertEqual(self.store.insert_rows([self.row])["inserted"],1); self.assertEqual(self.store.insert_rows([self.row])["duplicates"],1)
 def test_source_revision_preserved_latest_selected(self):
  self.store.insert_rows([self.row],"2026-12-04T16:00:00+08:00")
  revised=dict(self.row,close=94732.0,source_payload_sha256="revision",raw_source_record=["TAIEX_TR","94732"])
  self.store.insert_rows([revised],"2026-12-04T17:00:00+08:00")
  self.assertEqual(self.store.get_series("TWSE","TAIEX","total_return")[0]["adjusted_close"],94732.0)
  self.assertEqual(self.store.coverage()[0]["session_count"],1)
 def test_rejects_invalid_close_and_market(self):
  with self.assertRaisesRegex(ValueError,"positive"): self.store.insert_rows([dict(self.row,close=0)])
  with self.assertRaisesRegex(ValueError,"market"): self.store.insert_rows([dict(self.row,market="TPEX")])
if __name__=="__main__": unittest.main()
