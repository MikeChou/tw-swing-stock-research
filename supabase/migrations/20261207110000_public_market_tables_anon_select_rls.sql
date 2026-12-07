-- Public read-only access for official market reference data.
-- RLS remains enabled; anon receives SELECT only and no write privileges.

alter table public.stock_master enable row level security;
alter table public.daily_prices enable row level security;
alter table public.institutional_flows enable row level security;

revoke all privileges on table
  public.stock_master,
  public.daily_prices,
  public.institutional_flows
from anon;

grant select on table
  public.stock_master,
  public.daily_prices,
  public.institutional_flows
to anon;

drop policy if exists anon_read_stock_master on public.stock_master;
create policy anon_read_stock_master
  on public.stock_master
  for select
  to anon
  using (true);

drop policy if exists anon_read_daily_prices on public.daily_prices;
create policy anon_read_daily_prices
  on public.daily_prices
  for select
  to anon
  using (true);

drop policy if exists anon_read_institutional_flows on public.institutional_flows;
create policy anon_read_institutional_flows
  on public.institutional_flows
  for select
  to anon
  using (true);
