import os,sys,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.sector_rotation import compare_industry_snapshots
class SectorRotationTests(unittest.TestCase):
 def snapshots(self,old,new):
  b={"market":"TWSE","industry_code":"01","industry_dictionary_version":"v1","member_count":5}
  return ({"as_of":"2026-10-01","industries":[dict(b,median_relative_20=old,positive_breadth_20=.4)]},{"as_of":"2026-11-01","industries":[dict(b,median_relative_20=new,positive_breadth_20=.7)]})
 def test_strengthening_and_weakening_states(self):
  old,new=self.snapshots(-.02,.03); self.assertEqual(compare_industry_snapshots(old,new)["industries"][0]["rotation_state"],"strengthening")
  old,new=self.snapshots(.03,-.02); old["industries"][0]["positive_breadth_20"]=.7; new["industries"][0]["positive_breadth_20"]=.4
  self.assertEqual(compare_industry_snapshots(old,new)["industries"][0]["rotation_state"],"weakening")
 def test_market_and_dictionary_version_never_cross_match(self):
  old,new=self.snapshots(.01,.02); new["industries"][0]["market"]="TPEx"
  self.assertEqual(compare_industry_snapshots(old,new)["matched_industry_count"],0)
 def test_requires_later_snapshot(self):
  old,new=self.snapshots(.01,.02); new["as_of"]=old["as_of"]
  with self.assertRaisesRegex(ValueError,"later"): compare_industry_snapshots(old,new)
 def test_rejects_invalid_calendar_date(self):
  old,new=self.snapshots(.01,.02); new["as_of"]="2026-02-30"
  with self.assertRaisesRegex(ValueError,"real ISO"): compare_industry_snapshots(old,new)
 def test_rejects_noncanonical_date(self):
  old,new=self.snapshots(.01,.02); new["as_of"]="2026-2-03"
  with self.assertRaisesRegex(ValueError,"canonical"): compare_industry_snapshots(old,new)
 def test_duplicate_industry_keys_rejected(self):
  old,new=self.snapshots(.01,.02); old["industries"].append(dict(old["industries"][0]))
  with self.assertRaisesRegex(ValueError,"duplicate"): compare_industry_snapshots(old,new)
if __name__=="__main__": unittest.main()
