import os,sys,tempfile,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.industry_snapshot_store import IndustrySnapshotStore
class IndustrySnapshotStoreTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.store=IndustrySnapshotStore(os.path.join(self.tmp.name,"industry.sqlite"))
  self.rows=[
   {"market":"TWSE","industry_code":"24","industry_dictionary_version":"v1","member_count":5,"median_relative_20":.12,"median_relative_60":.2,"positive_breadth_20":.8,"positive_breadth_60":.6,"leaders":["2330","2454"]},
   {"market":"TPEx","industry_code":"24","industry_dictionary_version":"v1","member_count":3,"median_relative_20":.08,"median_relative_60":.1,"positive_breadth_20":2/3,"positive_breadth_60":1/3,"leaders":["3105"]}]
 def tearDown(self): self.tmp.cleanup()
 def test_save_read_market_isolated(self):
  self.store.save_snapshot("2026-12-04",self.rows,"2026-12-04T08:00:00+08:00")
  got=self.store.get_snapshot("2026-12-04",market="TPEx")
  self.assertEqual(len(got["industries"]),1); self.assertEqual(got["industries"][0]["leaders"],["3105"])
 def test_identical_batch_is_idempotent(self):
  a=self.store.save_snapshot("2026-12-04",self.rows,"2026-12-04T08:00:00+08:00")
  b=self.store.save_snapshot("2026-12-04",self.rows,"2026-12-04T09:00:00+08:00")
  self.assertEqual(a["batch_id"],b["batch_id"]); self.assertTrue(b["duplicate_batch"])
  self.assertEqual(len(self.store.list_snapshots()),1)
 def test_same_date_revision_is_preserved(self):
  self.store.save_snapshot("2026-12-04",self.rows,"2026-12-04T08:00:00+08:00")
  changed=[dict(r,median_relative_20=r["median_relative_20"]+.01) for r in self.rows]
  b=self.store.save_snapshot("2026-12-04",changed,"2026-12-04T09:00:00+08:00")
  self.assertEqual(len(self.store.list_snapshots()),2)
  self.assertEqual(self.store.get_snapshot("2026-12-04")["batch_id"],b["batch_id"])
 def test_rejects_empty_and_invalid_breadth(self):
  with self.assertRaisesRegex(ValueError,"empty"): self.store.save_snapshot("2026-12-04",[])
  with self.assertRaisesRegex(ValueError,"between 0 and 1"):
   self.store.save_snapshot("2026-12-04",[dict(self.rows[0],positive_breadth_20=1.2)])
 def test_rejects_duplicate_key_and_invalid_date(self):
  with self.assertRaisesRegex(ValueError,"duplicate"): self.store.save_snapshot("2026-12-04",[self.rows[0],self.rows[0]])
  with self.assertRaisesRegex(ValueError,"real ISO"): self.store.save_snapshot("2026-02-30",self.rows)
if __name__=="__main__": unittest.main()
