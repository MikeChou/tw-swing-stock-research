import os,sys,tempfile,unittest
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","src"))
from tw_swing.index_backfill import iter_weekdays,backfill_indices,backfill_indices_for_dates,validate_trading_dates_by_market
class IndexBackfillTests(unittest.TestCase):
 def test_weekdays_and_validation(self):
  self.assertEqual(iter_weekdays("2026-12-04","2026-12-07"),["2026-12-04","2026-12-07"])
  with self.assertRaises(ValueError): iter_weekdays("2026-02-30","2026-03-01")
  with self.assertRaises(ValueError): iter_weekdays("2026-12-08","2026-12-07")

 def test_explicit_trading_dates_skip_weekday_holidays_and_keep_market_calendars_separate(self):
  tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
  calls={"TWSE":[],"TPEx":[]}
  def make(market,code):
   def fetch(day):
    calls[market].append(day)
    return [{"market":market,"index_code":code,"index_type":"total_return","trade_date":day,"close":1000.0,
      "price_adjustment":"total_return_index","source_endpoint":"https://example.invalid","source_payload_sha256":market+day,
      "raw_source_record":[market,day]}]
   return fetch
  dates={"TWSE":["2026-12-03","2026-12-04"],"TPEx":["2026-12-04"]}
  result=backfill_indices_for_dates(dates,os.path.join(tmp.name,"i.sqlite"),os.path.join(tmp.name,"cp.json"),
      retries=1,delay_seconds=0,sleep=lambda _:None,
      fetchers={"TWSE":make("TWSE","TAIEX"),"TPEx":make("TPEx","OTC_INDEX")})
  self.assertEqual(result["counts"]["completed"],3)
  self.assertEqual(calls,dates)
  self.assertEqual(result["date_count"],2)

 def test_explicit_trading_dates_reject_weekends_duplicates_and_unknown_markets(self):
  with self.assertRaisesRegex(ValueError,"weekend"):
   validate_trading_dates_by_market({"TWSE":["2026-12-05"]})
  with self.assertRaisesRegex(ValueError,"duplicates"):
   validate_trading_dates_by_market({"TWSE":["2026-12-04","2026-12-04"]})
  with self.assertRaisesRegex(ValueError,"unsupported"):
   validate_trading_dates_by_market({"OTC":["2026-12-04"]})

 def test_backfill_checkpoint_resume_and_market_separation(self):
  tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
  calls={"TWSE":0,"TPEx":0}
  def make(market,code):
   def fetch(day):
    calls[market]+=1
    return [{"market":market,"index_code":code,"index_type":"total_return","trade_date":day,"close":1000.0,
      "price_adjustment":"total_return_index","source_endpoint":"https://example.invalid","source_payload_sha256":market+day,
      "raw_source_record":[market,day]}]
   return fetch
  args=( "2026-12-04","2026-12-04",os.path.join(tmp.name,"i.sqlite"),os.path.join(tmp.name,"cp.json"))
  fetchers={"TWSE":make("TWSE","TAIEX"),"TPEx":make("TPEx","OTC_INDEX")}
  first=backfill_indices(*args,retries=1,delay_seconds=0,sleep=lambda _:None,fetchers=fetchers)
  second=backfill_indices(*args,retries=1,delay_seconds=0,sleep=lambda _:None,fetchers=fetchers)
  self.assertEqual(first["counts"]["completed"],2); self.assertEqual(second["counts"]["skipped"],2)
  self.assertEqual(calls,{"TWSE":1,"TPEx":1})
 def test_failures_are_checkpointed_and_not_marked_complete(self):
  tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
  def fail(_): raise RuntimeError("source unavailable")
  result=backfill_indices("2026-12-04","2026-12-04",os.path.join(tmp.name,"i.sqlite"),os.path.join(tmp.name,"cp.json"),
      retries=1,delay_seconds=0,sleep=lambda _:None,fetchers={"TWSE":fail})
  self.assertEqual(result["counts"]["failed"],1); self.assertFalse(result["checkpoint"]["completed"])
  self.assertIn("TWSE|2026-12-04",result["checkpoint"]["failures"])
if __name__=="__main__": unittest.main()
