import os,sys,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.research_output import build_research_watchlist

def inputs():
 return {"closes":[100+i*.2 for i in range(60)],"volumes":[1000]*20+[1500],
 "sector_rs20":.05,"revenue_yoy":.12,"revenue_3m_trend":.08,
 "foreign_net_5":100,"trust_net_5":20,"dealer_net_5":-10,
 "foreign_net_20":300,"trust_net_20":50,"dealer_net_20":-20,
 "pe":22,"eps":5.2,"sector_breadth":.7}
def record(market="TWSE",symbol="2330"):
 return {"market":market,"symbol":symbol,"name":"測試股票","trade_date":"2026-12-04","score_inputs":inputs()}

class ResearchOutputTests(unittest.TestCase):
 def test_explainable_candidate(self):
  r=build_research_watchlist([record()]); self.assertEqual(r["candidate_count"],1)
  x=r["items"][0]; self.assertEqual(x["rank"],1); self.assertEqual(x["model_version"],"0.1-provisional")
  self.assertEqual(set(x["analysis_modules"]),{"industry","fundamental","institutional","technical","volume","valuation","risk"})
  self.assertEqual(round(sum(x["score_components"].values()),2),x["score"])
  self.assertTrue(x["reasons"]); self.assertTrue(x["observation_conditions"])
 def test_missing_input_excluded_not_zero_filled(self):
  bad=record("TPEX","3105"); bad["score_inputs"]["revenue_yoy"]=None
  r=build_research_watchlist([record(),bad]); self.assertEqual(r["eligible_count"],1)
  self.assertEqual(r["ignored_count"],1); self.assertEqual(r["excluded"][0]["reason"],"missing_required_scoring_input")
 def test_market_isolation_and_limit(self):
  r=build_research_watchlist([record(),record("TPEX","3105"),record("BAD","9999")],limit=1)
  self.assertEqual(r["candidate_count"],1); self.assertEqual(r["ignored_count"],1)
 def test_limit_validation(self):
  with self.assertRaisesRegex(ValueError,"limit_must_be_positive_integer"): build_research_watchlist([],0)

if __name__=="__main__": unittest.main()
