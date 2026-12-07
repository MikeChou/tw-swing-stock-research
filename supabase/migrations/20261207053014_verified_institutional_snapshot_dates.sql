create or replace view public.v_verified_institutional_snapshot_dates
with (security_barrier = true)
as
select
  case when r.market = 'TPEx' then 'TPEX' else r.market end as market,
  r.data_date as trade_date,
  nullif(r.report->>'captured_at', '')::timestamptz as captured_at,
  r.rows_inserted,
  count(f.symbol)::integer as matched_rows,
  count(distinct f.symbol)::integer as unique_symbols
from public.data_ingestion_runs r
join public.institutional_flows f
  on f.market = r.market
 and f.trade_date = r.data_date
 and f.captured_at = nullif(r.report->>'captured_at', '')::timestamptz
where r.pipeline_name = 'institutional_daily_snapshot'
  and r.status = 'succeeded'
  and r.error_count = 0
  and r.rows_inserted > 0
  and r.report->>'validation' = 'passed'
group by r.market, r.data_date, r.report->>'captured_at', r.rows_inserted
having count(f.symbol) = r.rows_inserted
   and count(distinct f.symbol) = r.rows_inserted;
comment on view public.v_verified_institutional_snapshot_dates is
  'Only fully matched institutional snapshot dates with succeeded ingestion markers; exposes no raw payload.';
grant select on public.v_verified_institutional_snapshot_dates to anon, authenticated;
