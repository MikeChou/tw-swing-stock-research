-- Initial additive schema for the Taiwan swing-stock research data platform.
-- All tables are private by default: RLS is enabled and no anon/authenticated
-- policies are created. Server-side ingestion must use a protected secret key.

create table if not exists public.stock_master (
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  name text not null,
  company_name text,
  industry_code text,
  industry_name text,
  industry_dictionary_version text,
  instrument_type text not null default 'unclassified',
  listing_status text not null,
  listing_date date,
  source_report_date text,
  source_endpoint text not null,
  captured_at timestamptz not null,
  raw_payload jsonb,
  primary key (market, symbol)
);
create index if not exists idx_stock_master_industry on public.stock_master(market, industry_code);

create table if not exists public.daily_prices (
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  trade_date date not null,
  open numeric(18,6) not null check (open > 0),
  high numeric(18,6) not null check (high > 0),
  low numeric(18,6) not null check (low > 0),
  close numeric(18,6) not null check (close > 0),
  volume_shares numeric(24,2) not null check (volume_shares >= 0),
  turnover_twd numeric(24,2) not null check (turnover_twd >= 0),
  change numeric(18,6),
  trade_count numeric(18,2),
  source_note text not null default '',
  source_endpoint text not null,
  source_period text not null,
  source_volume_unit text,
  source_turnover_unit text,
  captured_at timestamptz not null default now(),
  primary key (market, symbol, trade_date),
  check (high >= greatest(open, close, low)),
  check (low <= least(open, close, high))
);
create index if not exists idx_daily_prices_date on public.daily_prices(trade_date);
create index if not exists idx_daily_prices_symbol_date on public.daily_prices(market, symbol, trade_date desc);

create table if not exists public.corporate_action_events (
  event_id text primary key,
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  effective_date date not null,
  event_type text not null,
  event_kind text not null default '',
  cash_dividend numeric(18,6),
  stock_dividend_ratio numeric(18,10),
  cash_increase_price numeric(18,6),
  cash_increase_ratio numeric(18,10),
  previous_close numeric(18,6),
  reference_price numeric(18,6),
  adjustment_factor numeric(24,12),
  source_endpoint text not null,
  source_record_type text not null,
  raw_payload jsonb not null,
  raw_payload_sha256 text not null,
  captured_at timestamptz not null default now()
);
create index if not exists idx_corporate_actions_symbol_date on public.corporate_action_events(market,symbol,effective_date);
create index if not exists idx_corporate_actions_date on public.corporate_action_events(effective_date);

create table if not exists public.adjusted_daily_prices (
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  trade_date date not null,
  raw_close numeric(18,6) not null check (raw_close > 0),
  adjustment_factor numeric(24,12) not null check (adjustment_factor > 0),
  adjusted_close numeric(18,6) not null check (adjusted_close > 0),
  adjustment_basis_date date not null,
  adjustment_method_version text not null,
  event_history_completeness text not null default 'not_certified'
    check (event_history_completeness in ('not_certified','certified')),
  source_run_id uuid,
  calculated_at timestamptz not null default now(),
  primary key (market,symbol,trade_date,adjustment_basis_date,adjustment_method_version)
);
create index if not exists idx_adjusted_prices_lookup on public.adjusted_daily_prices(market,symbol,adjustment_basis_date,trade_date);

create table if not exists public.index_history_records (
  record_id text primary key,
  market text not null check (market in ('TWSE','TPEx')),
  index_code text not null,
  index_type text not null check (index_type in ('price','total_return')),
  trade_date date not null,
  close numeric(20,8) not null check (close > 0),
  price_adjustment text not null check (price_adjustment in ('index_level','total_return_index')),
  source_endpoint text not null,
  source_payload_sha256 text not null,
  raw_source_record jsonb not null,
  captured_at timestamptz not null
);
create index if not exists idx_index_history_lookup on public.index_history_records(market,index_code,index_type,trade_date,captured_at);

create table if not exists public.institutional_flows (
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  trade_date date not null,
  foreign_net numeric(24,2),
  trust_net numeric(24,2),
  dealer_net numeric(24,2),
  total_net numeric(24,2),
  available_at timestamptz,
  captured_at timestamptz not null default now(),
  source_endpoint text not null,
  raw_payload jsonb not null,
  raw_payload_sha256 text not null,
  schema_version text not null,
  primary key (market,symbol,trade_date,captured_at)
);
create index if not exists idx_institutional_flows_lookup on public.institutional_flows(market,symbol,trade_date desc);

create table if not exists public.monthly_revenue (
  market text not null check (market in ('TWSE','TPEx')),
  symbol text not null,
  revenue_month date not null,
  revenue_twd numeric(24,2),
  revenue_yoy_pct numeric(12,6),
  available_at timestamptz,
  captured_at timestamptz not null default now(),
  source_endpoint text not null,
  raw_payload jsonb not null,
  raw_payload_sha256 text not null,
  schema_version text not null,
  primary key (market,symbol,revenue_month,captured_at)
);
create index if not exists idx_monthly_revenue_lookup on public.monthly_revenue(market,symbol,revenue_month desc);

create table if not exists public.data_ingestion_runs (
  run_id uuid primary key default gen_random_uuid(),
  pipeline_name text not null,
  source_name text not null,
  market text check (market in ('TWSE','TPEx')),
  data_date date,
  started_at timestamptz not null,
  finished_at timestamptz,
  status text not null check (status in ('running','succeeded','partial','failed')),
  rows_read integer not null default 0 check (rows_read >= 0),
  rows_inserted integer not null default 0 check (rows_inserted >= 0),
  rows_updated integer not null default 0 check (rows_updated >= 0),
  error_count integer not null default 0 check (error_count >= 0),
  code_version text,
  report jsonb not null default '{}'::jsonb
);
create index if not exists idx_ingestion_runs_recent on public.data_ingestion_runs(started_at desc);

create table if not exists public.data_quality_checks (
  check_id uuid primary key default gen_random_uuid(),
  run_id uuid references public.data_ingestion_runs(run_id),
  check_name text not null,
  market text check (market in ('TWSE','TPEx')),
  symbol text,
  data_date date,
  status text not null check (status in ('passed','warning','failed','not_certified')),
  expected_value jsonb,
  actual_value jsonb,
  details jsonb not null default '{}'::jsonb,
  checked_at timestamptz not null default now()
);
create index if not exists idx_quality_checks_date on public.data_quality_checks(checked_at desc);
create index if not exists idx_quality_checks_run on public.data_quality_checks(run_id);

alter table public.stock_master enable row level security;
alter table public.daily_prices enable row level security;
alter table public.corporate_action_events enable row level security;
alter table public.adjusted_daily_prices enable row level security;
alter table public.index_history_records enable row level security;
alter table public.institutional_flows enable row level security;
alter table public.monthly_revenue enable row level security;
alter table public.data_ingestion_runs enable row level security;
alter table public.data_quality_checks enable row level security;

comment on table public.daily_prices is 'Official unadjusted daily OHLCV history; keyed by market, symbol and trading date.';
comment on table public.adjusted_daily_prices is 'Versioned backward-adjusted close history; certification is fail-closed.';
comment on table public.corporate_action_events is 'Append-only official corporate action evidence with raw payload and SHA-256.';
comment on table public.index_history_records is 'Append-only official benchmark index levels with raw source evidence.';
comment on table public.institutional_flows is 'Point-in-time institutional flow observations; missing values remain NULL.';
comment on table public.monthly_revenue is 'Monthly revenue observations with distinct period, availability and capture timestamps.';
