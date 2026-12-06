import os,sys,unittest
from datetime import date,timedelta
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.relative_strength import calculate_relative_strength
def rows(growth=.01,count=61):
 return [{"trade_date":(date(2026,1,1)+timedelta(days=i)).isoformat(),"adjusted_close":100*(1+growth)**i,"price_adjustment":"adjusted","event_history_completeness":"certified","benchmark_history_completeness":"certified"} for i in range(count)]
class RelativeStrengthTests(unittest.TestCase):
 def test_calculates_20_and_60_session_returns(self):
  r=calculate_relative_strength(rows(.02),rows(.01)); self.assertEqual(r["observations"],61)
  self.assertAlmostEqual(r["return_20"],1.02**20-1); self.assertAlmostEqual(r["return_60"],1.02**60-1); self.assertGreater(r["relative_20"],0)
 def test_requires_adjusted_prices_and_61_sessions(self):
  with self.assertRaisesRegex(ValueError,"at least 61"): calculate_relative_strength(rows(count=60),rows(count=60))
  raw=rows(); raw[0]["price_adjustment"]="unadjusted"
  with self.assertRaisesRegex(ValueError,"non-adjusted"): calculate_relative_strength(raw,rows())
 def test_requires_61_common_sessions(self):
  b=rows(); b[0]["trade_date"]="2025-12-31"
  with self.assertRaisesRegex(ValueError,"overlap requires 61"): calculate_relative_strength(rows(),b)
 def test_peer_percentile_omits_invalid_short_and_stale_peers(self):
  short=rows(count=30); raw=rows(); raw[0]["price_adjustment"]="unadjusted"; stale=rows(.04); stale.pop()
  r=calculate_relative_strength(rows(.02),rows(.01),{"better":rows(.03),"weaker":rows(.005),"short":short,"raw":raw,"stale":stale})
  self.assertEqual(r["peer_count_20"],2); self.assertEqual(r["peer_percentile_20"],50.0)
 def test_peer_with_missing_common_session_is_omitted(self):
  incomplete=rows(.03); incomplete.pop(20)
  r=calculate_relative_strength(rows(.02),rows(.01),{"incomplete":incomplete})
  self.assertEqual(r["peer_count_20"],0); self.assertIsNone(r["peer_percentile_20"])
 def test_total_return_index_is_valid_benchmark_but_raw_index_is_not(self):
  benchmark=rows(.01)
  for row in benchmark: row["price_adjustment"]="total_return_index"
  self.assertIn("benchmark_return_20",calculate_relative_strength(rows(.02),benchmark))
  for row in benchmark: row["price_adjustment"]="index_level"
  with self.assertRaisesRegex(ValueError,"unsupported price state"): calculate_relative_strength(rows(.02),benchmark)
 def test_requires_certified_corporate_action_and_benchmark_history(self):
  stock=rows(); benchmark=rows(.01)
  stock[0]["event_history_completeness"]="not_certified"
  with self.assertRaisesRegex(ValueError,"stock history is not certified"):
   calculate_relative_strength(stock,benchmark)
  stock=rows(); benchmark=rows(.01)
  benchmark[0]["benchmark_history_completeness"]="not_certified"
  with self.assertRaisesRegex(ValueError,"benchmark history is not certified"):
   calculate_relative_strength(stock,benchmark)
 def test_duplicate_dates_rejected(self):
  stock=rows(); stock[-1]["trade_date"]=stock[-2]["trade_date"]
  with self.assertRaisesRegex(ValueError,"duplicate"): calculate_relative_strength(stock,rows())
if __name__=="__main__": unittest.main()
