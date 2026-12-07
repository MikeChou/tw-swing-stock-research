create or replace view public.v_verified_institutional_flows
with (security_barrier = true)
as
select
  case when f.market = 'TPEx' then 'TPEX' else f.market end as market,
  f.symbol,
  f.trade_date,
  f.foreign_net,
  f.trust_net,
  f.dealer_net,
  f.total_net,
  f.captured_at,
  f.source_endpoint
from public.institutional_flows f
where exists (
  select 1
  from public.data_ingestion_runs r
  where r.pipeline_name = 'institutional_daily_snapshot'
    and r.market = f.market
    and r.data_date = f.trade_date
    and r.status = 'succeeded'
    and r.error_count = 0
    and r.rows_inserted > 0
    and r.report->>'validation' = 'passed'
    and nullif(r.report->>'captured_at', '')::timestamptz = f.captured_at
);
comment on view public.v_verified_institutional_flows is
  'Public, column-limited institutional flow reader. Exposes only rows matched to a succeeded, validated ingestion run by market/date/captured_at. Raw payloads and hashes are not exposed.';
grant select on public.v_verified_institutional_flows to anon, authenticated;
