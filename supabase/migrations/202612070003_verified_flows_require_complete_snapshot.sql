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
  from public.v_verified_institutional_snapshot_dates d
  where d.market = case when f.market = 'TPEx' then 'TPEX' else f.market end
    and d.trade_date = f.trade_date
    and d.captured_at = f.captured_at
);

comment on view public.v_verified_institutional_flows is
  'Public, column-limited reader. Exposes only rows in a fully matched succeeded snapshot. Raw payloads and hashes are not exposed.';
grant select on public.v_verified_institutional_flows to anon, authenticated;
