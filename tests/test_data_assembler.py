import os,sys,unittest
from datetime import date,timedelta
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.data_assembler import assemble_score_inputs

ASOF="2026-12-04"; CUTOFF="2026-12-04T23:59:00+08:00"
DATES=[(date(2026,12,4)-timedelta(days=i)).isoformat() for i in range(100) if (date(2026,12,4)-timedelta(days=i)).weekday()<5]
DATES=sorted(DATES)[-60:]
def fixture(symbol="2330",market="TWSE"):
 sec=[{"market":market,"symbol":symbol,"name":"測試","listing_status":"listed","instrument_type":"common_stock"}]
 prices=[{"market":market,"symbol":symbol,"trade_date":d,"close":100+i,"adjusted_close":None,"volume_shares":1000+i} for i,d in enumerate(DATES)]
 flows=[{"market":market,"symbol":symbol,"trade_date":d,"foreign_net":10,"trust_net":5,"dealer_net":-2,"total_net":13,"available_at":CUTOFF} for d in DATES[-20:]]
 revenue=[{"market":market,"symbol":symbol,"revenue_month":m,"revenue_yoy_pct":.1,"revenue_3m_trend":.08,"available_at":CUTOFF} for m in ("2026-09-01","2026-10-01","2026-11-01")]
 valuation=[{"market":market,"symbol":symbol,"pe":20,"eps":5,"available_at":"2026-12-03T12:00:00+08:00"}]
 industry=[{"market":market,"symbol":symbol,"trade_date":ASOF,"sector_rs20":.05,"sector_breadth":.6,"certified":True}]
 return sec,prices,flows,revenue,valuation,industry

class DataAssemblerTests(unittest.TestCase):
 def run_fixture(self,parts):
  sec,p,f,r,v,i=parts
  return assemble_score_inputs(securities=sec,prices=p,market_trade_dates={("TPEX" if sec[0]["market"]=="TPEx" else sec[0]["market"]):DATES},institutional=f,revenue=r,valuation=v,industry=i,as_of_date=ASOF,as_of_timestamp=CUTOFF)
 def test_complete_records_for_five_securities_across_markets(self):
  allparts=[fixture("2330","TWSE"),fixture("2454","TWSE"),fixture("2317","TWSE"),fixture("3105","TPEx"),fixture("6488","TPEx")]
  flat=[sum((x[i] for x in allparts),[]) for i in range(6)]
  securities,prices,flows,revenue,valuation,industry=flat
  result=assemble_score_inputs(securities=securities,prices=prices,market_trade_dates={"TWSE":DATES,"TPEX":DATES},institutional=flows,revenue=revenue,valuation=valuation,industry=industry,as_of_date=ASOF,as_of_timestamp=CUTOFF)
  self.assertEqual(result["eligible_count"],5);self.assertEqual(result["excluded_count"],0)
  self.assertEqual(len(result["records"][0]["score_inputs"]["closes"]),60)
  self.assertEqual(result["records"][0]["score_inputs"]["foreign_net_20"],200)
 def test_missing_revenue_not_zero_filled(self):
  parts=list(fixture());parts[3]=parts[3][:2]
  result=self.run_fixture(parts)
  self.assertEqual(result["eligible_count"],0)
  self.assertEqual(result["excluded"][0]["reason"],"insufficient_point_in_time_revenue_history")
 def test_nonconsecutive_revenue_months_are_excluded(self):
  parts=list(fixture());parts[3][1]["revenue_month"]="2026-08-01"
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"nonconsecutive_revenue_months")
 def test_future_available_at_is_excluded(self):
  parts=fixture();parts[4][0]["available_at"]="2026-12-05T09:00:00+08:00"
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"missing_point_in_time_valuation")
 def test_institutional_mismatch_excludes_stock(self):
  parts=fixture();parts[2][0]["total_net"]=999
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"institutional_total_mismatch")
 def test_uncertified_adjusted_close_is_excluded(self):
  parts=fixture();parts[1][0]["adjusted_close"]=99
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"uncertified_adjusted_close")
 def test_certified_adjusted_close_requires_method_version(self):
  parts=fixture();parts[1][0].update({"adjusted_close":99,"event_history_completeness":"certified"})
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"uncertified_adjusted_close")
 def test_duplicate_price_session_is_excluded(self):
  parts=fixture();parts[1].append(dict(parts[1][0]))
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"duplicate_price_trade_date")
 def test_duplicate_institutional_session_is_excluded(self):
  parts=fixture();parts[2].append(dict(parts[2][0]))
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"duplicate_institutional_trade_date")
 def test_duplicate_certified_industry_snapshot_is_excluded(self):
  parts=fixture();parts[5].append(dict(parts[5][0]))
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"duplicate_certified_industry_snapshot")
 def test_unverified_industry_is_excluded(self):
  parts=fixture();parts[5][0]["certified"]=False
  result=self.run_fixture(parts)
  self.assertEqual(result["excluded"][0]["reason"],"missing_certified_industry_relative_strength")

if __name__=="__main__":unittest.main()
