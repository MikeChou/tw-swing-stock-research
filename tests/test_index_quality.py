import unittest
from tw_swing.index_quality import audit_benchmark_readiness
class IndexQualityTests(unittest.TestCase):
 def rows(self,market,code):
  from datetime import date,timedelta
  start=date(2026,1,1); out=[]
  for i in range(61):
   day=(start+timedelta(days=i)).isoformat()
   out.append({"market":market,"index_code":code,"index_type":"total_return","trade_date":day,"close":100+i,"price_adjustment":"total_return_index"})
  return out
 def test_61_shared_sessions_ready(self):
  r=audit_benchmark_readiness(self.rows("TWSE","TAIEX"),self.rows("TPEx","OTC_INDEX"))
  self.assertTrue(r["ready"]); self.assertEqual(r["common_sessions"],61)
 def test_three_sessions_not_ready(self):
  r=audit_benchmark_readiness(self.rows("TWSE","TAIEX")[:3],self.rows("TPEx","OTC_INDEX")[:3])
  self.assertFalse(r["ready"]); self.assertIn("insufficient_common_total_return_sessions",r["blockers"])
 def test_price_index_rejected(self):
  tw=self.rows("TWSE","TAIEX"); tw[0]["index_type"]="price"; tw[0]["price_adjustment"]="index_level"
  r=audit_benchmark_readiness(tw,self.rows("TPEx","OTC_INDEX")); self.assertFalse(r["ready"])
  self.assertIn("not_total_return_index",r["errors"]["TWSE"])
 def test_duplicate_dates_rejected(self):
  tw=self.rows("TWSE","TAIEX"); tw.append(dict(tw[0]))
  r=audit_benchmark_readiness(tw,self.rows("TPEx","OTC_INDEX")); self.assertFalse(r["ready"])
if __name__=="__main__": unittest.main()
